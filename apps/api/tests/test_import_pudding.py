"""Rules in infra/scripts/import_pudding_shades.py."""
import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).resolve().parents[3] / "infra" / "scripts" / "import_pudding_shades.py"
_spec = importlib.util.spec_from_file_location("import_pudding_shades", _path)
imp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(imp)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("140 for light skin with warm yellow undertones", "warm"),
        ("Soft Medium 11 for very light cool skin with pink undertones", "cool"),
        ("430 Rio (for tan skin w/ golden olive undertones)", "olive"),
        ("WN 118 Amber (deep, warm-neutral undertones)", "neutral"),
        ("NC20 (light beige w/ neutral golden undertone for light skin)", "neutral"),
        ("440 Neutral (deep skin w/ neutral undertones and subtle red tones)", "neutral"),
        ("Classic Beige", None),
    ],
)
def test_undertone_from_description(text, expected):
    assert imp.undertone_from_text(text) == expected


def row(**kw):
    base = {"brand": "Brand", "product": "Foundation", "description": "", "imgAlt": "",
            "name": "NA", "specific": "NA", "hex": "#C68642"}
    base.update(kw)
    return base


def test_convert_keeps_names_and_cleans_description():
    shade, reason = imp.convert(row(name="Amber", specific="WN 118", description="WN 118 Amber (deep, warm undertones)  selected"))
    assert reason is None
    assert shade["shade_name"] == "Amber" and shade["shade_code"] == "WN 118"
    assert shade["description"] == "WN 118 Amber (deep, warm undertones)"
    assert shade["undertone"] == "warm" and shade["undertone_source"] == "label"
    assert shade["colour_source"] == "approximate" and shade["verified"] is False


def test_code_suffix_used_when_description_is_silent():
    shade, _ = imp.convert(row(name="Nude", specific="10C", description="10C Nude"))
    assert (shade["undertone"], shade["undertone_source"]) == ("cool", "code")


def test_colour_fallback_never_guesses_olive():
    shade, _ = imp.convert(row(name="Fair", description="Fair", hex="#C8B89A"))  # muted, high hue
    assert shade["undertone_source"] == "colour" and shade["undertone"] != "olive"


@pytest.mark.parametrize("hex_code", ["#FFFFFF", "#808080", "#3050C0", "#000000"])
def test_non_foundation_swatches_are_skipped(hex_code):
    shade, reason = imp.convert(row(name="X", hex=hex_code))
    assert shade is None and reason


def test_rows_without_any_name_are_skipped():
    assert imp.convert(row())[0] is None
