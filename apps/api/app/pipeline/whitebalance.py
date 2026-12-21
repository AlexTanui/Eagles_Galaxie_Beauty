"""Colour-cast estimation and correction.

A warm bulb, a blue screen or a beauty filter tints the whole photo, and the
skin reading with it. We estimate the colour of the light from things that
should be neutral grey or white:

* the whites of the eyes (located from face landmarks), the most reliable
  reference on a selfie because everyone has them;
* low-saturation background pixels (walls, white clothing), using
  shades-of-grey (Finlayson & Trezzi, 2004), a robust grey-world variant.

Strongly coloured surfaces (a blue wall, a red top) are excluded, so they
aren't mistaken for a cast. Correction is a von Kries scaling in linear RGB,
applied at 70% strength: colour constancy from one photo is never certain, and
under-correcting does less harm than over-correcting.

Separately, real skin of every tone falls inside a narrow hue band. A reading
outside it means the colours are distorted beyond what we can safely fix.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.pipeline.color import _linear_to_srgb, _srgb_to_linear, hue_angle, rgb_to_lab

STRENGTH = 0.7  # fraction of the estimated cast that is removed
MIN_CAST = 0.04  # below this the photo is treated as neutral
STRONG_CAST = 0.10  # above this the user is told about the lighting
MAX_GAIN = 1.4
MINKOWSKI_P = 4
MAX_SATURATION = 0.35  # background pixels more colourful than this are ignored
MIN_SKIN_DISTANCE = 0.04  # rg-chromaticity distance from the skin; closer pixels may be skin
MIN_NEUTRAL_FRACTION = 0.03

# Hue angle (degrees, CIELAB) of measured facial skin, fair to deep, in daylight.
# Generous bounds: only clearly unnatural readings fall outside.
SKIN_HUE_RANGE = (35.0, 80.0)


@dataclass
class CastEstimate:
    illuminant: np.ndarray  # linear RGB, mean 1.0; (1, 1, 1) is neutral
    strength: float  # max deviation of a channel from neutral
    source: str  # "eyes", "scene", "eyes+scene" or "none"

    @property
    def gains(self) -> np.ndarray:
        if self.strength < MIN_CAST:
            return np.ones(3)
        g = self.illuminant ** -STRENGTH
        g = g / g.mean()
        return np.clip(g, 1 / MAX_GAIN, MAX_GAIN)

    @property
    def description(self) -> str:
        """Name of the tint, from the hue of a grey lit by the estimated light."""
        grey = _linear_to_srgb(np.clip(0.2 * self.illuminant, 0, 1)) * 255
        _, a, b = rgb_to_lab(grey)
        h = hue_angle(a, b)
        for upper, name in ((40, "pink"), (75, "orange"), (110, "yellow"), (200, "green"), (290, "blue"), (330, "purple")):
            if h < upper:
                return name
        return "pink"


def _saturation(rgb: np.ndarray) -> np.ndarray:
    mx = rgb.max(axis=-1)
    mn = rgb.min(axis=-1)
    return np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)


def _shades_of_grey(lin: np.ndarray) -> np.ndarray:
    e = np.power(np.mean(np.power(lin, MINKOWSKI_P), axis=0), 1 / MINKOWSKI_P)
    return e / e.mean()


def _sclera_pixels(rgb: np.ndarray, eyes, eye_dist: float) -> np.ndarray:
    """Brightest low-saturation pixels around each eye centre."""
    h, w, _ = rgb.shape
    r = max(int(eye_dist * 0.22), 3)
    found = []
    for ex, ey in eyes:
        x0, x1 = max(int(ex) - r, 0), min(int(ex) + r + 1, w)
        y0, y1 = max(int(ey) - r // 2, 0), min(int(ey) + r // 2 + 1, h)
        patch = rgb[y0:y1, x0:x1].reshape(-1, 3)
        if len(patch) < 10:
            continue
        lum = patch.mean(axis=1)
        bright = patch[(lum >= np.percentile(lum, 85)) & (lum > 90) & (patch.max(axis=1) < 250)]
        bright = bright[_saturation(bright) < 0.35]
        found.append(bright)
    return np.concatenate(found) if found else np.empty((0, 3))


def _rg(px: np.ndarray) -> np.ndarray:
    total = np.maximum(px.sum(axis=-1, keepdims=True), 1e-6)
    return (px / total)[..., :2]


def estimate_cast(rgb: np.ndarray, skin_pixels: np.ndarray, face=None) -> CastEstimate:
    """rgb: HxWx3 sRGB 0..255. skin_pixels: Nx3 raw skin samples, used to keep skin
    (neck, arms, a beige wall under the same light is fine) out of the scene estimate."""
    estimates, weights, sources = [], [], []

    if face is not None:
        (lx, ly), (rx, ry) = face.eyes
        eye_dist = float(np.hypot(rx - lx, ry - ly))
        sclera = _sclera_pixels(rgb, face.eyes, eye_dist)
        if len(sclera) >= 12:
            estimates.append(_shades_of_grey(_srgb_to_linear(sclera / 255.0)))
            weights.append(0.6)
            sources.append("eyes")

    h, w, _ = rgb.shape
    usable = np.ones((h, w), bool)
    if face is not None:
        x0, y0, x1, y1 = face.box
        usable[y0:y1, x0:x1] = False  # skin, lips, hair and eyes all live here
    px = rgb[usable]
    lum = px.mean(axis=1)
    keep = (lum > 40) & (px.max(axis=1) < 250) & (_saturation(px) < MAX_SATURATION)
    if len(skin_pixels):
        skin_rg = np.median(_rg(skin_pixels), axis=0)
        keep &= np.linalg.norm(_rg(px) - skin_rg, axis=1) > MIN_SKIN_DISTANCE
    neutral = px[keep]
    if len(neutral) >= MIN_NEUTRAL_FRACTION * h * w:
        estimates.append(_shades_of_grey(_srgb_to_linear(neutral / 255.0)))
        weights.append(0.4)
        sources.append("scene")

    if not estimates:
        return CastEstimate(np.ones(3), 0.0, "none")
    e = np.average(np.stack(estimates), axis=0, weights=weights)
    e = e / e.mean()
    return CastEstimate(e, float(np.abs(e - 1).max()), "+".join(sources))


def apply_gains(rgb_pixels: np.ndarray, gains: np.ndarray) -> np.ndarray:
    """Scale sRGB 0..255 pixels in linear light."""
    lin = _srgb_to_linear(rgb_pixels / 255.0) * gains
    return _linear_to_srgb(np.clip(lin, 0, 1)) * 255.0


def skin_hue_plausible(a: float, b: float) -> bool:
    lo, hi = SKIN_HUE_RANGE
    return lo <= hue_angle(a, b) <= hi
