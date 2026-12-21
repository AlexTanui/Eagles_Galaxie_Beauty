"""Lighting-cast correction, skin-hue sanity check and undertone consistency."""
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.pipeline import skin as skin_mod
from app.pipeline import whitebalance as wb
from app.pipeline.color import _linear_to_srgb, _srgb_to_linear, delta_e_2000, rgb_to_lab
from app.pipeline.matcher import COMPATIBLE, rank_shades
from app.pipeline.skin import sample_skin
from app.pipeline.undertone import build_profile
from app.services.assistant import template_summary
from tests.test_face import FAKE_FACE, png

TRUE_SKIN = (210, 150, 120)
WARM_BULB = np.array([1.25, 1.0, 0.72])  # linear-light channel gains of an incandescent bulb


@pytest.fixture(autouse=True)
def no_real_detector(monkeypatch):
    monkeypatch.setattr(skin_mod, "detect_faces", lambda rgb: [])


def scene(skin_rgb, background=(150, 150, 150), cast=None, eyes=False, seed=0):
    h, w = 640, 480
    img = np.empty((h, w, 3)); img[:] = background
    yy, xx = np.mgrid[0:h, 0:w]
    img[((xx - 240) / 153) ** 2 + ((yy - 320) / 243) ** 2 <= 1] = skin_rgb
    if eyes:  # whites of the eyes, where FAKE_FACE puts them
        for ex, ey in FAKE_FACE.eyes:
            img[((xx - ex) / 14) ** 2 + ((yy - ey) / 6) ** 2 <= 1] = (215, 215, 212)
    if cast is not None:
        img = _linear_to_srgb(np.clip(_srgb_to_linear(img / 255) * cast, 0, 1)) * 255
    img += np.random.default_rng(seed).normal(0, 2, img.shape)
    return png(img)


def true_lab(rgb=TRUE_SKIN):
    return tuple(rgb_to_lab(np.array([rgb], float))[0])


def test_neutral_photo_is_not_corrected():
    s = sample_skin(scene(TRUE_SKIN))
    assert s.cast is None
    assert s.colour_reliability == 1.0
    assert not any("tint" in w for w in s.warnings)


def test_colourful_background_is_not_mistaken_for_a_cast():
    s = sample_skin(scene(TRUE_SKIN, background=(40, 60, 90)))  # saturated blue wall
    assert s.cast is None


def test_warm_bulb_cast_is_detected_and_corrected(monkeypatch):
    photo = scene(TRUE_SKIN, cast=WARM_BULB)
    corrected = sample_skin(photo)
    assert corrected.cast and corrected.cast["tint"] in ("orange", "yellow")
    assert any("tint" in w for w in corrected.warnings)
    assert corrected.colour_reliability < 1.0

    monkeypatch.setattr(skin_mod, "estimate_cast", lambda *a: wb.CastEstimate(np.ones(3), 0.0, "none"))
    raw = sample_skin(photo)
    err_raw = delta_e_2000(raw.lab, true_lab())
    err_fixed = delta_e_2000(corrected.lab, true_lab())
    assert err_fixed < err_raw * 0.6, (err_raw, err_fixed)


def test_eye_whites_are_used_as_reference(monkeypatch):
    monkeypatch.setattr(skin_mod, "detect_faces", lambda rgb: [FAKE_FACE])
    # Saturated background: the eyes are the only neutral reference.
    s = sample_skin(scene(TRUE_SKIN, background=(40, 60, 90), cast=WARM_BULB, eyes=True))
    assert s.cast and s.cast["reference"] == "eyes"
    assert delta_e_2000(s.lab, true_lab()) < 6


def test_unnatural_skin_hue_lowers_reliability():
    s = sample_skin(scene((200, 110, 110)))  # hue ~24 deg: no real skin looks like this
    assert any("don't look natural" in w for w in s.warnings)
    assert s.colour_reliability <= 0.2


def test_unreliable_photo_hands_undertone_to_quiz():
    lab = true_lab((220, 160, 140))  # photo reads cool
    quiz = {"jewellery": "gold", "sun_reaction": "burns"}  # quiz split warm/cool
    trusted = build_profile(lab, quiz, image_reliability=1.0)
    distrusted = build_profile(lab, quiz, image_reliability=0.2)
    gap = lambda p: p.undertone_scores["cool"] - p.undertone_scores["warm"]
    assert gap(distrusted) < gap(trusted)
    assert trusted.photo_reliable and not distrusted.photo_reliable


@pytest.mark.parametrize("undertone", ["cool", "neutral", "warm", "olive"])
def test_shades_stay_in_the_stated_undertone_family(undertone):
    pinkish = (65.0, 36.0, 19.0)  # the kind of reading that used to pull in cool shades
    for m in rank_shades(pinkish, undertone, limit=5):
        assert m.shade.undertone in COMPATIBLE[undertone]


def test_disagreement_offers_alternative_shade():
    r = TestClient(app).post(
        "/analyse",
        files={"image": ("s.png", scene((220, 160, 140)), "image/png")},
        data={"jewellery": "gold", "vein_colour": "green", "sun_reaction": "tans"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["profile"]["undertone"] == "warm"
    assert body["profile"]["image_undertone"] == "cool"
    assert all(s["undertone"] in COMPATIBLE["warm"] for s in body["recommendations"])
    assert body["alternative"]["undertone"] == "cool"
    assert "also swatch" in body["summary"]


def test_low_confidence_summary_does_not_recommend_confidently():
    result = {
        "confidence": 0.2,
        "profile": {"depth": "light-medium", "undertone": "warm", "image_undertone": "cool"},
        "recommendations": [{"shade_name": "Reference 135W", "delta_e": 9.3, "verified": False}],
    }
    text = template_summary(result)
    assert "couldn't get a confident reading" in text and "retake" in text
