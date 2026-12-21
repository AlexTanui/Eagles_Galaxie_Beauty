"""Rank foundation shades against a measured skin colour."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Tuple

from app.pipeline.color import delta_e_2000, hex_to_lab, lab_to_hex

SHADES_DIR = Path(__file__).resolve().parents[1] / "data" / "shades"

# Extra distance added when a shade's undertone differs from the user's.
_UNDERTONE_PENALTY = {
    frozenset({"cool", "warm"}): 3.0,
    frozenset({"cool", "olive"}): 3.0,
    frozenset({"warm", "olive"}): 1.5,
}
_NEUTRAL_PENALTY = 1.5

# Shade undertones we recommend for each skin undertone. Keeping the list inside
# these families means the shades never contradict the undertone we tell the user.
COMPATIBLE = {
    "cool": {"cool", "neutral"},
    "neutral": {"neutral", "cool", "warm"},
    "warm": {"warm", "neutral"},
    "olive": {"olive", "warm", "neutral"},
}


@dataclass(frozen=True)
class Shade:
    brand: str
    product: str
    shade_name: str
    shade_code: Optional[str]
    undertone: str
    lab: Tuple[float, float, float]
    hex: str
    verified: bool


@dataclass
class Match:
    shade: Shade
    delta_e: float
    score: float


@lru_cache(maxsize=1)
def load_shades(directory: Path = SHADES_DIR) -> Tuple[Shade, ...]:
    shades: List[Shade] = []
    for path in sorted(directory.glob("*.json")):
        for s in json.loads(path.read_text())["shades"]:
            lab = tuple(s["lab"]) if s.get("lab") else tuple(float(v) for v in hex_to_lab(s["hex"]))
            shades.append(
                Shade(
                    brand=s["brand"],
                    product=s.get("product", ""),
                    shade_name=s["shade_name"],
                    shade_code=s.get("shade_code"),
                    undertone=s.get("undertone", "neutral"),
                    lab=lab,
                    hex=s.get("hex") or lab_to_hex(lab),
                    verified=bool(s.get("verified", False)),
                )
            )
    if not shades:
        raise RuntimeError(f"No shade tables found in {directory}")
    return tuple(shades)


def undertone_penalty(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if "neutral" in (a, b):
        return _NEUTRAL_PENALTY
    return _UNDERTONE_PENALTY.get(frozenset({a, b}), 2.0)


def rank_shades(lab, undertone: str, limit: int = 5, shades=None) -> List[Match]:
    shades = shades if shades is not None else load_shades()
    matches = []
    for shade in shades:
        de = delta_e_2000(lab, shade.lab)
        matches.append(Match(shade, round(de, 2), round(de + undertone_penalty(undertone, shade.undertone), 2)))
    matches.sort(key=lambda m: m.score)
    allowed = COMPATIBLE.get(undertone, set(COMPATIBLE))
    in_family = [m for m in matches if m.shade.undertone in allowed]
    # Other families only fill the list if a shade table lacks enough compatible shades.
    matches = in_family + [m for m in matches if m.shade.undertone not in allowed]

    # Best overall first, then make sure the list isn't all one brand when several exist.
    picked: List[Match] = []
    seen_brands = set()
    for m in matches:
        if m.shade.brand not in seen_brands:
            picked.append(m)
            seen_brands.add(m.shade.brand)
    for m in matches:
        if len(picked) >= limit:
            break
        if m not in picked:
            picked.append(m)
    picked.sort(key=lambda m: (m.shade.undertone not in allowed, m.score))
    return picked[:limit]


def match_confidence(best_delta_e: float, quality: float, agreement: bool) -> float:
    """0..1. ~1 dE is a near-invisible difference; beyond ~10 the match is poor."""
    closeness = max(0.0, 1.0 - best_delta_e / 12.0)
    conf = closeness * quality * (1.0 if agreement else 0.9)
    return round(min(conf, 0.95), 2)
