import pytest
from fastapi.testclient import TestClient

from oap.server import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(str(tmp_path / "t.sqlite3")))


def ev(i, student="ama", skill="fractions", correct=True, mastery=0.5, at="2026-11-26T10:00:00Z"):
    return {"id": f"00000000-{i:04d}", "student": student, "classCode": "jhs2a", "item": f"{skill}-01",
            "skill": skill, "correct": correct, "mastery": mastery, "at": at}


def test_the_same_batch_twice_stores_each_event_once(client):
    batch = {"events": [ev(1), ev(2)]}
    assert client.post("/api/events", json=batch).json() == {"held": [ev(1)["id"], ev(2)["id"]]}
    assert client.post("/api/events", json=batch).json()["held"] == [ev(1)["id"], ev(2)["id"]]
    assert client.get("/api/class/jhs2a").json()["students"]["ama"]["fractions"]["answers"] == 2


def test_overlapping_batches(client):
    client.post("/api/events", json={"events": [ev(1), ev(2)]})
    r = client.post("/api/events", json={"events": [ev(2), ev(3)]}).json()
    assert r["held"] == [ev(2)["id"], ev(3)["id"]]
    assert client.get("/api/class/jhs2a").json()["students"]["ama"]["fractions"]["answers"] == 3


def test_class_view_uses_each_students_latest_mastery(client):
    client.post("/api/events", json={"events": [
        ev(1, mastery=0.4, at="2026-11-26T10:00:00Z"), ev(2, mastery=0.97, at="2026-11-26T10:05:00Z"),
        ev(3, student="kofi", skill="percent", correct=False, mastery=0.2)]})
    s = client.get("/api/class/jhs2a").json()["students"]
    assert s["ama"]["fractions"] == {"mastery": 0.97, "answers": 2, "correct": 2}
    assert s["kofi"]["percent"]["correct"] == 0
    page = client.get("/teacher", params={"code": "jhs2a"}).text
    assert "percent: 1 of 2 not yet mastered" in page and "kofi" in page


def test_bad_events_are_rejected_whole(client):
    bad = ev(1) | {"mastery": 1.5}
    assert client.post("/api/events", json={"events": [ev(2), bad]}).status_code == 422
    assert client.get("/api/class/jhs2a").json()["students"] == {}


def test_teacher_page_escapes_names(client):
    client.post("/api/events", json={"events": [ev(1, student="<script>x</script>")]})
    page = client.get("/teacher", params={"code": "jhs2a"}).text
    assert "<script>x" not in page and "&lt;script&gt;" in page
