from fastapi.testclient import TestClient

from app.main import app
from tests.test_pipeline import selfie

client = TestClient(app)


def analyse(rgb, **form):
    return client.post("/analyse", files={"image": ("s.png", selfie(rgb), "image/png")}, data=form)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_full_flow_with_session():
    sid = client.post("/sessions").json()["session_id"]
    r = analyse((198, 134, 66), session_id=sid, vein_colour="green", jewellery="gold", sample_x="0.5", sample_y="0.45")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["session_id"] == sid
    assert body["profile"]["undertone"] == "warm"
    assert len(body["recommendations"]) == 5
    assert body["recommendations"][0]["rank"] == 1
    assert 0 < body["confidence"] <= 0.95
    assert client.get(f"/results/{sid}").json()["skin"]["hex"].startswith("#")


def test_deeper_skin_gets_deeper_shades():
    light = analyse((241, 204, 180)).json()
    deep = analyse((92, 56, 38)).json()
    assert light["profile"]["depth_level"] < deep["profile"]["depth_level"]
    lab = lambda r: r["recommendations"][0]
    assert int(lab(light)["shade_code"][:3]) < int(lab(deep)["shade_code"][:3])


def test_unknown_session_404():
    assert analyse((198, 134, 66), session_id="nope").status_code == 404


def test_invalid_quiz_answer_422():
    assert analyse((198, 134, 66), vein_colour="rainbow").status_code == 422


def test_bad_image_422_has_friendly_message():
    r = client.post("/analyse", files={"image": ("x.png", b"junk", "image/png")})
    assert r.status_code == 422 and "couldn't read" in r.json()["detail"]


def test_chat_requires_analysis():
    assert client.post("/assistant/chat", json={"session_id": "missing", "messages": []}).status_code == 404


def test_chat_disabled_returns_503():
    sid = analyse((198, 134, 66)).json()["session_id"]
    r = client.post("/assistant/chat", json={"session_id": sid, "messages": []})
    assert r.status_code == 503


def test_result_survives_new_connection_and_can_be_deleted():
    sid = analyse((198, 134, 66)).json()["session_id"]
    # A fresh client stands in for another worker process reading the same database.
    other = TestClient(app)
    assert other.get(f"/results/{sid}").status_code == 200
    assert other.delete(f"/results/{sid}").status_code == 204
    assert client.get(f"/results/{sid}").status_code == 404
    assert client.delete(f"/results/{sid}").status_code == 404


def test_expired_results_are_hidden_and_purged(monkeypatch):
    from app.core import config
    from app.utils import store

    sid = analyse((198, 134, 66)).json()["session_id"]
    monkeypatch.setattr(config, "RESULT_TTL_HOURS", 0)
    assert client.get(f"/results/{sid}").status_code == 404
    monkeypatch.setattr(store, "_last_purge", 0.0)
    store.create_session()  # triggers the purge
    assert not store.session_exists(sid)
