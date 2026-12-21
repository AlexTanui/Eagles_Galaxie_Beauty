"""Generate the Eagle Galaxies reference shade palette.

20 depth steps x 4 undertones, spaced across the range of measured human
facial skin colour in CIELAB. These are NOT real brand shades: they are a
neutral reference scale used until measured brand swatch data is added
(see apps/api/app/data/shades/README.md).

Run from the repo root:
    apps/api/.venv/bin/python infra/scripts/generate_reference_shades.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api"))

import numpy as np  # noqa: E402

from app.pipeline.color import lab_to_hex  # noqa: E402

OUT = ROOT / "apps" / "api" / "app" / "data" / "shades" / "eagle_reference.json"

# Undertone = hue angle (degrees) in the a*b* plane and a chroma multiplier.
UNDERTONES = {
    "C": ("cool", 45.0, 1.0),
    "N": ("neutral", 54.0, 1.0),
    "W": ("warm", 62.0, 1.0),
    "O": ("olive", 68.0, 0.85),
}
STEPS = 20
L_LIGHT, L_DEEP = 85.0, 20.0
# Chroma of camera-measured facial skin rises from fair to medium, then eases
# off for deep skin. Knots: (depth 0..1, chroma).
CHROMA_KNOTS = ([0.0, 0.25, 0.45, 0.7, 1.0], [16.0, 24.0, 31.0, 28.0, 22.0])


def main() -> None:
    shades = []
    for i in range(STEPS):
        t = i / (STEPS - 1)  # 0 = lightest, 1 = deepest
        L = L_LIGHT - (L_LIGHT - L_DEEP) * t
        base_chroma = float(np.interp(t, *CHROMA_KNOTS))
        for code, (undertone, hue, chroma_scale) in UNDERTONES.items():
            c = base_chroma * chroma_scale
            lab = [round(L, 2), round(c * math.cos(math.radians(hue)), 2), round(c * math.sin(math.radians(hue)), 2)]
            number = 100 + (i + 1) * 5
            shades.append(
                {
                    "brand": "Eagle Galaxies",
                    "product": "Reference Scale",
                    "shade_name": f"Reference {number}{code}",
                    "shade_code": f"{number}{code}",
                    "undertone": undertone,
                    "lab": lab,
                    "hex": lab_to_hex(lab),
                    "verified": False,
                }
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out = {
        "source": {"id": "eagle-reference", "name": "generated reference scale", "colour_source": "reference"},
        # Used only when no real brand shade table is present (see matcher.load_shades).
        "fallback": True,
        "shades": shades,
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {len(shades)} shades to {OUT}")


if __name__ == "__main__":
    main()
