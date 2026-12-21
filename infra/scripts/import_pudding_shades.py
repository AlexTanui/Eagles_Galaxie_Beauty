"""Import brand foundation shades from The Pudding's "foundation-names" dataset.

Source: https://github.com/the-pudding/data/tree/master/foundation-names
        (allShades.csv: 6,816 shades from Sephora and Ulta US, January 2021)
Licence: MIT, Copyright (c) 2019 The Pudding.

The colours were extracted from each shade's swatch image on the retailer's
site, so they are APPROXIMATE: photo lighting and retouching vary, and some
shades have since been reformulated or discontinued. Each imported shade is
marked colour_source="approximate" and shown that way in the app.

Undertone comes from the retailer's own shade description where it says so
("light skin with warm yellow undertones"), otherwise from the swatch colour.

Run from the repo root:
    apps/api/.venv/bin/python infra/scripts/import_pudding_shades.py
    apps/api/.venv/bin/python infra/scripts/import_pudding_shades.py --csv path/to/allShades.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.pipeline.color import chroma, hex_to_lab, hue_angle  # noqa: E402
from app.pipeline.undertone import _image_undertone_scores, _top  # noqa: E402

# Pinned to a commit so re-running the import gives the same file.
COMMIT = "b82e60f0f135f65255602dce5dbc655167ffc117"
URL = f"https://raw.githubusercontent.com/the-pudding/data/{COMMIT}/foundation-names/allShades.csv"
OUT = ROOT / "apps" / "api" / "app" / "data" / "shades" / "pudding_2021.json"

# Words in shade descriptions and what they say about undertone.
UNDERTONE_WORDS = {
    "cool": ("cool", "pink", "pinkish", "rosy", "rose", "red", "reddish"),
    "warm": ("warm", "golden", "gold", "yellow", "yellowish", "peach", "peachy", "caramel"),
    "neutral": ("neutral",),
}
# A shade labelled e.g. "warm-neutral" or "neutral golden" counts as neutral: it
# suits both, and our matcher treats neutral as compatible with warm and cool.
NEUTRAL_TIEBREAK = 0.2

# Swatch colours outside these bounds are failed extractions (white page
# background, grey placeholder, a coloured badge), not foundation.
MAX_L, MIN_L = 97.0, 12.0
MIN_CHROMA = 4.0
HUE_RANGE = (15.0, 95.0)

# Single-letter undertone suffix on a shade code: "10C", "200N", "T4N", "355W".
# Mixed suffixes (MAC's NC/NW, "CN") mean different things per brand, so they're skipped.
CODE_SUFFIX = re.compile(r"\d\s?([CNWOYPG])$", re.I)
CODE_UNDERTONE = {"C": "cool", "P": "cool", "N": "neutral", "W": "warm", "Y": "warm", "G": "warm", "O": "olive"}

NOISE = re.compile(r"\s*(selected|out of stock|sold out|new!?|limited edition)\s*", re.I)


def clean(text: str) -> str:
    text = NOISE.sub(" ", text or "")
    return re.sub(r"\s+", " ", text).strip(" -,")


def na(value: str):
    value = (value or "").strip()
    return None if value in ("", "NA") else value


def undertone_from_text(text: str):
    words = re.findall(r"[a-z]+", text.lower())
    if "olive" in words:
        return "olive"
    scores = {u: sum(words.count(w) for w in vocab) for u, vocab in UNDERTONE_WORDS.items()}
    if scores["neutral"]:
        scores["neutral"] += NEUTRAL_TIEBREAK
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else None


def convert(row: dict):
    """Returns (shade dict, None) or (None, reason it was skipped)."""
    hex_code = na(row.get("hex"))
    if not hex_code:
        return None, "no colour"
    lab = [round(float(v), 2) for v in hex_to_lab(hex_code)]
    L, a, b = lab
    if not (MIN_L <= L <= MAX_L) or chroma(a, b) < MIN_CHROMA:
        return None, "swatch not a foundation colour"
    if not (HUE_RANGE[0] <= hue_angle(a, b) <= HUE_RANGE[1]):
        return None, "swatch not a foundation colour"

    description = clean(row.get("description") or row.get("imgAlt") or "")
    name, code = na(row.get("name")), na(row.get("specific"))
    if not (name or code):
        return None, "no shade name"

    undertone = undertone_from_text(description)
    source = "label"
    if undertone is None:
        suffix = CODE_SUFFIX.search(code or "") or CODE_SUFFIX.search(name or "")
        if suffix:
            undertone, source = CODE_UNDERTONE[suffix.group(1).upper()], "code"
    if undertone is None:
        undertone = _top(_image_undertone_scores(a, b)) or "neutral"
        source = "colour"
        if undertone == "olive":
            # Swatch photos are often washed out, which looks olive; only trust the brand's label for olive.
            undertone = "warm"

    return {
        "brand": clean(row["brand"]),
        "product": clean(row["product"]),
        "shade_name": name or code,
        "shade_code": code if name else None,
        "description": description or None,
        "undertone": undertone,
        "undertone_source": source,
        "hex": hex_code.lower() if hex_code.startswith("#") else f"#{hex_code.lower()}",
        "lab": lab,
        "colour_source": "approximate",
        "verified": False,
    }, None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--csv", type=Path, help="Local copy of allShades.csv (default: download)")
    args = parser.parse_args()

    if args.csv:
        text = args.csv.read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(URL, timeout=60) as resp:
            text = resp.read().decode("utf-8")

    shades, skipped, seen = [], Counter(), set()
    for row in csv.DictReader(io.StringIO(text)):
        shade, reason = convert(row)
        if shade is None:
            skipped[reason] += 1
            continue
        key = (shade["brand"].lower(), shade["product"].lower(), shade["shade_name"].lower(), shade["shade_code"])
        if key in seen:
            skipped["duplicate"] += 1
            continue
        seen.add(key)
        shades.append(shade)

    shades.sort(key=lambda s: (s["brand"].lower(), s["product"].lower(), -s["lab"][0]))
    out = {
        "source": {
            "id": "pudding-2021",
            "name": "The Pudding, foundation-names dataset (Sephora and Ulta US, January 2021)",
            "url": "https://github.com/the-pudding/data/tree/master/foundation-names",
            "commit": COMMIT,
            "licence": "MIT, Copyright (c) 2019 The Pudding",
            "colour_source": "approximate",
            "note": "Colours extracted from retailer swatch images; approximate, and some shades may be discontinued.",
        },
        "shades": shades,
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    by_source = Counter(s["undertone_source"] for s in shades)
    by_tone = Counter(s["undertone"] for s in shades)
    print(f"Wrote {len(shades)} shades from {len({s['brand'] for s in shades})} brands to {OUT.relative_to(ROOT)}")
    print(f"Undertone from label: {by_source['label']}, code: {by_source['code']}, colour: {by_source['colour']}")
    print("Undertones:", dict(by_tone))
    print("Skipped:", dict(skipped))


if __name__ == "__main__":
    main()
