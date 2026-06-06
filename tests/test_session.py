import io

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)

FAKE_AUDIO = b"0" * 500


def test_session_start_interview_opening():
    res = client.post("/api/session/start", json={"scenario_id": "interview"})
    assert res.status_code == 200
    data = res.json()
    assert data["scenario_id"] == "interview"
    assert data["scenario_name"] == "Job Interview"
    assert data["role_label"] == "Hiring Manager"
    assert data["theme"] == "interview"
    assert data["mode"] == "turn"
    assert "introduce yourself" in data["opening_reply"].lower()


def test_session_start_realtime_mode(monkeypatch: pytest.MonkeyPatch):
    from backend.app.api import session as session_api
    from backend.app.core.scenario_variants import get_variant

    monkeypatch.setattr(
        session_api,
        "pick_variant",
        lambda scenario_id, rng=None: get_variant(scenario_id, "italian"),
    )

    res = client.post(
        "/api/session/start",
        json={"scenario_id": "ordering", "mode": "realtime"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "realtime"
    assert data["scenario_id"] == "ordering"
    assert data["variant_id"] == "italian"
    assert data["variant_label"] == "Bella Pasta Trattoria"
    assert data["scene_description"]
    assert "意大利" in data["scene_description"]
    assert data["opening_reply"]
    assert "Bella Pasta" not in data["opening_reply"]
    assert data["mock_opening"] is True


def test_session_start_ordering_opening():
    res = client.post("/api/session/start", json={"scenario_id": "ordering"})
    assert res.status_code == 200
    data = res.json()
    assert "cafe" in data["opening_reply"].lower() or "welcome" in data["opening_reply"].lower()
    assert data["role_label"] == "Waiter"


def test_session_start_meeting_opening():
    res = client.post("/api/session/start", json={"scenario_id": "meeting"})
    assert res.status_code == 200
    data = res.json()
    assert data["role_label"] == "Team Lead"
    assert "update" in data["opening_reply"].lower()


def test_session_unknown_scenario():
    res = client.post("/api/session/start", json={"scenario_id": "unknown"})
    assert res.status_code == 404


def test_session_transcript_includes_opening_and_dialogue():
    start = client.post(
        "/api/session/start",
        json={"scenario_id": "interview", "mode": "realtime"},
    )
    session_id = start.json()["session_id"]

    client.post(
        "/api/dialogue",
        data={"session_id": session_id},
        files={"audio": ("test.webm", io.BytesIO(FAKE_AUDIO), "audio/webm")},
    )

    res = client.get(f"/api/session/{session_id}/transcript")
    assert res.status_code == 200
    data = res.json()
    assert data["session_id"] == session_id
    assert data["mode"] == "realtime"
    assert len(data["turns"]) >= 3
    roles = [t["role"] for t in data["turns"]]
    assert roles[0] == "assistant"
    assert "user" in roles
    assert roles.count("assistant") >= 2


def test_session_transcript_unknown_session():
    res = client.get("/api/session/00000000-0000-0000-0000-000000000000/transcript")
    assert res.status_code == 404
