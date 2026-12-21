"""Selfie -> representative skin colour.

Pipeline: decode -> quality gate -> find face -> choose regions -> skin mask
-> colour-cast correction (app/pipeline/whitebalance.py) -> robust LAB estimate
-> skin-hue sanity check.

Regions, in order of preference:
1. A patch around the point the user tapped (her explicit choice wins).
2. Both cheeks, located from face landmarks (app/pipeline/face.py).
3. The central area of the photo, if no face is found.
A YCrCb skin mask then removes hair, eyes, lips, background and clothing.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.pipeline.color import rgb_to_lab
from app.pipeline.face import Face, cheek_regions, detect_faces
from app.pipeline.whitebalance import apply_gains, estimate_cast, skin_hue_plausible

MAX_SIDE = 640
MIN_SIDE = 160
MIN_SKIN_PIXELS = 400


class ImageQualityError(ValueError):
    """The photo cannot be analysed; the message is safe to show the user."""


@dataclass
class SkinSample:
    lab: Tuple[float, float, float]
    pixel_count: int
    quality_score: float  # 0..1, feeds confidence
    warnings: List[str] = field(default_factory=list)
    method: str = "centre"  # "tap", "face" or "centre"
    # Measured areas as (x0, y0, x1, y1) fractions of the image, for the UI to draw.
    regions: List[Tuple[float, float, float, float]] = field(default_factory=list)
    # How far the measured colour can be trusted for undertone (0..1). Lowered by
    # strong lighting casts and by readings outside the natural skin-hue range.
    colour_reliability: float = 1.0
    cast: Optional[dict] = None  # {"tint", "strength", "corrected", "reference"} when a cast was found


def load_image(data: bytes) -> np.ndarray:
    try:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)  # phone photos carry rotation in EXIF
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageQualityError("We couldn't read that file. Please upload a JPG or PNG photo.") from exc
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return np.asarray(img, dtype=np.float64)


def _skin_mask(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cr = (r - y) * 0.713 + 128
    cb = (b - y) * 0.564 + 128
    # Wide chrominance box so very light and very deep skin both pass;
    # luma bounds drop deep shadow and specular highlights.
    return (cr >= 133) & (cr <= 180) & (cb >= 70) & (cb <= 130) & (y > 25) & (y < 245) & (r > b)


def _sharpness(gray: np.ndarray) -> float:
    lap = (
        -4 * gray[1:-1, 1:-1]
        + gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
    )
    return float(lap.var())


def sample_skin(
    data: bytes,
    point: Optional[Tuple[float, float]] = None,
) -> SkinSample:
    """point: optional (x, y) in 0..1 image coordinates where the user tapped their skin."""
    rgb = load_image(data)
    h, w, _ = rgb.shape
    if min(h, w) < MIN_SIDE:
        raise ImageQualityError("This photo is too small. Please use a photo at least 400px wide.")

    warnings: List[str] = []
    quality = 1.0
    gray = rgb.mean(axis=-1)

    brightness = float(gray.mean())
    if brightness < 50:
        raise ImageQualityError("This photo is too dark. Face a window in daylight and try again.")
    if brightness < 80:
        warnings.append("The photo is a little dark, which can make shades read deeper than they are.")
        quality -= 0.15
    clipped = float((rgb.max(axis=-1) >= 250).mean())
    if clipped > 0.25:
        warnings.append("Parts of the photo are overexposed. Avoid direct sun or flash.")
        quality -= 0.15
    if _sharpness(gray) < 15:
        warnings.append("The photo looks blurry. Hold the camera steady for a sharper result.")
        quality -= 0.1

    faces = detect_faces(rgb)
    method, boxes, min_pixels, face = _choose_regions(rgb, point, faces, warnings)
    if method == "centre":
        quality -= 0.1

    pooled = []
    cheek_L = []
    for x0, y0, x1, y1 in boxes:
        roi = rgb[y0:y1, x0:x1]
        skin_px = roi[_skin_mask(roi)]
        pooled.append(skin_px)
        if method == "face" and len(skin_px) >= 30:
            cheek_L.append(float(np.median(rgb_to_lab(skin_px)[:, 0])))
    skin = np.concatenate(pooled) if pooled else np.empty((0, 3))

    if len(skin) < min_pixels and method == "face":
        # Cheeks hidden (hair, hands, beard): fall back to the whole face box.
        x0, y0, x1, y1 = face.box
        roi = rgb[y0:y1, x0:x1]
        skin = roi[_skin_mask(roi)]
        boxes, min_pixels = [face.box], MIN_SKIN_PIXELS // 2
        warnings.append("Your cheeks were partly covered, so we measured your whole face instead.")
        quality -= 0.05

    if len(skin) < min_pixels:
        if method == "tap":
            raise ImageQualityError(
                "We couldn't find enough skin where you tapped. Tap a clear area of your cheek or jaw."
            )
        raise ImageQualityError(
            "We couldn't find enough skin in this photo. Make sure your face fills most of the frame."
        )

    if len(cheek_L) == 2 and abs(cheek_L[0] - cheek_L[1]) > 8:
        warnings.append(
            "One side of your face is in shadow. Face the light straight on for a more accurate match."
        )
        quality -= 0.1

    # Lighting cast: estimate from eye whites and neutral background, then correct the skin.
    reliability = 1.0
    cast_info = None
    cast = estimate_cast(rgb, skin, face)
    if any(cast.gains != 1):
        skin = apply_gains(skin, cast.gains)
        cast_info = {
            "tint": cast.description,
            "strength": round(cast.strength, 3),
            "corrected": True,
            "reference": cast.source,
        }
        if cast.strength > 0.1:
            tint = cast.description
            article = "an" if tint[0] in "aeiou" else "a"
            tint_warning = (
                f"Your lighting gave the photo {article} {tint} tint. We corrected for it, but a photo "
                "facing a window in daylight gives the most accurate match."
            )
            warnings.append(tint_warning)
            quality -= min(0.25, cast.strength)
        reliability -= min(0.5, cast.strength * 1.5)

    lab = rgb_to_lab(skin)
    # Drop the darkest and brightest 20% (shadows, shine), then take the median.
    lo, hi = np.percentile(lab[:, 0], [20, 80])
    core = lab[(lab[:, 0] >= lo) & (lab[:, 0] <= hi)]
    if len(core) < 20:
        core = lab
    L, a, b = (float(v) for v in np.median(core, axis=0))

    spread = float(np.std(core[:, 0]))
    if spread > 9:
        warnings.append("Lighting across your face is uneven. Even, front-facing daylight works best.")
        quality -= 0.1

    if not skin_hue_plausible(a, b):
        # This warning covers the tint warning too; one message is clearer than two.
        warnings[:] = [w for w in warnings if "tint." not in w]
        warnings.append(
            "The colours in this photo don't look natural, possibly a filter or coloured light. We've relied "
            "more on your answers for undertone. Please retake in daylight before buying."
        )
        quality -= 0.25
        reliability = min(reliability, 0.2)

    return SkinSample(
        lab=(round(L, 2), round(a, 2), round(b, 2)),
        pixel_count=int(len(skin)),
        quality_score=max(quality, 0.3),
        warnings=warnings,
        method=method,
        regions=[(x0 / w, y0 / h, x1 / w, y1 / h) for x0, y0, x1, y1 in boxes],
        colour_reliability=round(max(reliability, 0.0), 2),
        cast=cast_info,
    )


def _choose_regions(rgb: np.ndarray, point, faces: List[Face], warnings: List[str]):
    """Returns (method, pixel boxes, minimum skin pixels needed, face or None).

    The face is returned for the tap method too: its eye whites help the cast estimate.
    """
    h, w, _ = rgb.shape
    if point is not None:
        px, py = min(max(point[0], 0.0), 1.0), min(max(point[1], 0.0), 1.0)
        half = max(int(min(h, w) * 0.08), 12)
        cx, cy = int(px * (w - 1)), int(py * (h - 1))
        box = (max(cx - half, 0), max(cy - half, 0), min(cx + half + 1, w), min(cy + half + 1, h))
        return "tap", [box], 80, (faces[0] if faces else None)

    if faces:
        face = faces[0]
        if len(faces) > 1:
            warnings.append("We found more than one face and measured the largest. A solo selfie works best.")
        if face.width < 0.2 * w:
            warnings.append("Your face is small in the photo. Move closer so it fills more of the frame.")
        boxes = cheek_regions(face, rgb.shape)
        if boxes:
            return "face", boxes, 60, face

    warnings.append("We couldn't find your face automatically. Tap your cheek on the photo for a precise reading.")
    box = (int(w * 0.25), int(h * 0.2), int(w * 0.75), int(h * 0.8))
    return "centre", [box], MIN_SKIN_PIXELS, None
