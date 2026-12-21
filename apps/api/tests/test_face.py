"""Face detection and cheek sampling.

The repo holds no photos of people, so landmark logic is tested with a fake
detector placed on synthetic faces; the real YuNet model is only checked for
loading and for not inventing faces.
"""
import io

import numpy as np
import pytest
from PIL import Image

from app.pipeline import face as face_mod
from app.pipeline import skin as skin_mod
from app.pipeline.color import delta_e_2000, rgb_to_lab
from app.pipeline.face import Face, cheek_regions, detect_faces
from app.pipeline.skin import sample_skin
from tests.test_pipeline import selfie

# Landmarks that fit the oval drawn by selfie() (480x640, centred).
FAKE_FACE = Face(
    box=(120, 150, 360, 500),
    eyes=((190.0, 270.0), (290.0, 270.0)),
    nose=(240.0, 330.0),
    mouth=((200.0, 390.0), (280.0, 390.0)),
    score=0.95,
)


def png(img):
    buf = io.BytesIO()
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def fake_detector(monkeypatch):
    faces = [FAKE_FACE]
    monkeypatch.setattr(skin_mod, "detect_faces", lambda rgb: list(faces))
    return faces


def test_real_model_loads_and_finds_no_face_in_blank_image():
    assert face_mod._get_detector() is not None, "YuNet model missing from app/models"
    blank = np.full((480, 640, 3), 128.0)
    assert detect_faces(blank) == []


def test_cheek_regions_sit_below_eyes_beside_nose():
    left, right = cheek_regions(FAKE_FACE, (640, 480, 3))
    for (x0, y0, x1, y1), (ex, ey) in zip((left, right), FAKE_FACE.eyes):
        assert y0 > ey  # below the eye
        assert y1 < FAKE_FACE.mouth[0][1]  # above the mouth
        assert x0 < ex + 25 and x1 > ex - 25  # roughly under the eye
    assert left[2] < FAKE_FACE.nose[0] < right[0]  # nose stays between the cheeks


def test_cheek_regions_are_clipped_to_image():
    edge = Face(box=(0, 0, 60, 80), eyes=((2.0, 20.0), (40.0, 20.0)), nose=(21.0, 40.0),
                mouth=((5.0, 60.0), (37.0, 60.0)), score=0.9)
    for x0, y0, x1, y1 in cheek_regions(edge, (80, 60, 3)):
        assert 0 <= x0 < x1 <= 60 and 0 <= y0 < y1 <= 80


def test_face_sampling_measures_cheeks(fake_detector):
    rgb = (198, 134, 66)
    s = sample_skin(selfie(rgb))
    assert s.method == "face"
    assert len(s.regions) == 2
    assert not any("couldn't find your face" in w for w in s.warnings)
    assert delta_e_2000(s.lab, tuple(rgb_to_lab(np.array([rgb], float))[0])) < 2
    assert s.quality_score == 1.0


def test_one_cheek_in_shadow_warns(fake_detector):
    img = np.empty((640, 480, 3)); img[:] = (40, 60, 90)
    yy, xx = np.mgrid[0:640, 0:480]
    oval = ((xx - 240) / 153) ** 2 + ((yy - 320) / 243) ** 2 <= 1
    img[oval & (xx < 240)] = (205, 150, 120)
    img[oval & (xx >= 240)] = (130, 90, 65)  # shadowed side
    s = sample_skin(png(img + np.random.default_rng(1).normal(0, 3, img.shape)))
    assert any("in shadow" in w for w in s.warnings)
    assert s.quality_score < 1.0


def test_multiple_faces_warns(fake_detector):
    fake_detector.append(Face(box=(10, 10, 40, 40), eyes=((15.0, 20.0), (30.0, 20.0)),
                              nose=(22.0, 26.0), mouth=((16.0, 32.0), (29.0, 32.0)), score=0.8))
    s = sample_skin(selfie((198, 134, 66)))
    assert s.method == "face"
    assert any("more than one face" in w for w in s.warnings)


def test_covered_cheeks_fall_back_to_face_box(monkeypatch):
    # Landmarks placed so the cheek patches land on background, not skin.
    off = Face(box=(120, 150, 360, 500), eyes=((40.0, 40.0), (140.0, 40.0)), nose=(90.0, 90.0),
               mouth=((50.0, 140.0), (130.0, 140.0)), score=0.9)
    monkeypatch.setattr(skin_mod, "detect_faces", lambda rgb: [off])
    s = sample_skin(selfie((198, 134, 66)))
    assert any("whole face" in w for w in s.warnings)
    assert len(s.regions) == 1


def test_no_face_falls_back_to_centre(monkeypatch):
    monkeypatch.setattr(skin_mod, "detect_faces", lambda rgb: [])
    s = sample_skin(selfie((198, 134, 66)))
    assert s.method == "centre"
    assert any("couldn't find your face" in w for w in s.warnings)


def test_tap_wins_over_face_detection(fake_detector):
    s = sample_skin(selfie((198, 134, 66)), point=(0.5, 0.5))
    assert s.method == "tap"
    (x0, y0, x1, y1), = s.regions
    assert x0 < 0.5 < x1 and y0 < 0.5 < y1  # measured where she tapped, not the cheeks


def test_api_reports_sampling(fake_detector):
    from fastapi.testclient import TestClient

    from app.main import app

    r = TestClient(app).post("/analyse", files={"image": ("s.png", selfie((198, 134, 66)), "image/png")})
    assert r.status_code == 200, r.text
    sampling = r.json()["sampling"]
    assert sampling["method"] == "face"
    assert len(sampling["regions"]) == 2
    assert all(0 <= v <= 1 for box in sampling["regions"] for v in box)
