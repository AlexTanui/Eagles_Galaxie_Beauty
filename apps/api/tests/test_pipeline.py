import io

import numpy as np
import pytest
from PIL import Image

from app.pipeline.color import delta_e_2000, hex_to_lab, lab_to_hex, rgb_to_lab
from app.pipeline.matcher import load_shades, match_confidence, rank_shades
from app.pipeline.skin import ImageQualityError, sample_skin
from app.pipeline.undertone import build_profile, classify_depth


def selfie(rgb, size=(480, 640), background=(40, 60, 90), noise=4, seed=0):
    """Synthetic 'selfie': a skin-coloured oval face on a blue-grey background."""
    rng = np.random.default_rng(seed)
    w, h = size
    img = np.empty((h, w, 3)); img[:] = background
    yy, xx = np.mgrid[0:h, 0:w]
    face = ((xx - w / 2) / (w * 0.32)) ** 2 + ((yy - h / 2) / (h * 0.38)) ** 2 <= 1
    img[face] = rgb
    img += rng.normal(0, noise, img.shape)
    buf = io.BytesIO()
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(buf, "PNG")
    return buf.getvalue()


# --- colour science -------------------------------------------------------

@pytest.mark.parametrize(
    "lab1,lab2,expected",  # Sharma, Wu & Dalal (2005) test data
    [
        ((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425),
        ((50, -1.3802, -84.2814), (50, 0, -82.7485), 1.0000),
        ((50, 2.5, 0), (73, 25, -18), 27.1492),
        ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
        ((22.7233, 20.0904, -46.694), (23.0331, 14.973, -42.5619), 2.0373),
    ],
)
def test_delta_e_2000_reference_values(lab1, lab2, expected):
    assert delta_e_2000(lab1, lab2) == pytest.approx(expected, abs=1e-4)


def test_lab_roundtrip():
    for hex_ in ("#f1c27d", "#8d5524", "#3b2219", "#ffdbac"):
        assert lab_to_hex(hex_to_lab(hex_)) == hex_


def test_white_is_L100():
    L, a, b = rgb_to_lab(np.array([255, 255, 255]))
    assert L == pytest.approx(100, abs=0.01) and abs(a) < 0.01 and abs(b) < 0.01


# --- classification -------------------------------------------------------

def test_depth_ordering():
    levels = [classify_depth(L, 16)[0] for L in (80, 68, 60, 56, 42, 30)]
    assert levels == ["fair", "light", "light-medium", "medium", "tan", "deep"]


def test_undertone_from_image():
    assert build_profile((65, 15, 12)).undertone == "cool"
    assert build_profile((65, 9.5, 21)).undertone == "warm"
    assert build_profile((65, 6.5, 18)).undertone == "olive"


def test_questionnaire_shifts_undertone_and_flags_disagreement():
    quiz = {"vein_colour": "blue", "jewellery": "silver", "sun_reaction": "burns"}
    p = build_profile((65, 10, 16.5), quiz)  # neutral-ish photo
    assert p.undertone == "cool"
    p2 = build_profile((65, 9.5, 21), quiz)  # clearly warm photo, cool answers
    assert not p2.agreement


# --- matching -------------------------------------------------------------

def reference_shades():
    """Only the generated reference scale (load_shades() skips it when brand tables exist)."""
    import shutil
    import tempfile
    from pathlib import Path

    from app.pipeline.matcher import SHADES_DIR

    tmp = Path(tempfile.mkdtemp())
    shutil.copy(SHADES_DIR / "eagle_reference.json", tmp)
    return load_shades(tmp)


def test_reference_palette_loaded():
    shades = reference_shades()
    assert len(shades) == 80
    assert {s.undertone for s in shades} == {"cool", "neutral", "warm", "olive"}
    assert all(s.colour_source == "reference" for s in shades)


def test_exact_shade_ranks_first():
    shades = reference_shades()
    target = next(s for s in shades if s.shade_code == "160W")
    best = rank_shades(target.lab, "warm", shades=shades)[0]
    assert best.shade.shade_code == "160W" and best.delta_e < 0.01


def test_undertone_penalty_changes_ranking():
    shades = reference_shades()
    by_code = {s.shade_code: s for s in shades}
    n, w = by_code["140N"].lab, by_code["140W"].lab
    lab = tuple((x + y) / 2 for x, y in zip(n, w))  # halfway between neutral and warm
    assert rank_shades(lab, "warm", shades=shades)[0].shade.shade_code == "140W"
    assert rank_shades(lab, "cool", shades=shades)[0].shade.shade_code == "140N"


def test_brand_table_replaces_reference_scale():
    shades = load_shades()
    assert len(shades) > 6000
    assert len({s.brand for s in shades}) > 100
    assert not any(s.colour_source == "reference" for s in shades)
    assert {s.undertone for s in shades} == {"cool", "neutral", "warm", "olive"}


def test_brand_matches_come_from_several_brands():
    top = rank_shades((65.0, 14.0, 24.0), "warm", limit=5)
    assert len({m.shade.brand for m in top}) == 5
    assert all(m.shade.colour_source == "approximate" for m in top)


def test_confidence_bounds():
    assert match_confidence(0, 1, True) == 0.95
    assert match_confidence(20, 1, True) == 0
    assert match_confidence(2, 1, False) < match_confidence(2, 1, True)


# --- skin sampling --------------------------------------------------------

@pytest.mark.parametrize(
    "rgb", [(241, 204, 180), (224, 172, 105), (198, 134, 66), (141, 85, 36), (92, 56, 38), (60, 36, 26)]
)
def test_sample_recovers_skin_colour(rgb):
    s = sample_skin(selfie(rgb))
    assert delta_e_2000(s.lab, rgb_to_lab(np.array(rgb, dtype=float))) < 2.0


def test_tap_point_sampling():
    s = sample_skin(selfie((141, 85, 36)), point=(0.5, 0.45))
    assert delta_e_2000(s.lab, rgb_to_lab(np.array([141, 85, 36.0]))) < 2.0


def test_tap_on_background_is_rejected():
    with pytest.raises(ImageQualityError):
        sample_skin(selfie((141, 85, 36)), point=(0.02, 0.02))


def test_dark_photo_rejected():
    with pytest.raises(ImageQualityError, match="too dark"):
        sample_skin(selfie((40, 25, 20), background=(10, 10, 10)))


def test_garbage_file_rejected():
    with pytest.raises(ImageQualityError):
        sample_skin(b"not an image")
