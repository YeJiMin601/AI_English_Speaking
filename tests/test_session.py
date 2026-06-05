from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_session_start_interview_opening():
    res = client.post("/api/session/start", json={"scenario_id": "interview"})
    assert res.status_code == 200
    data = res.json()
    assert data["scenario_id"] == "interview"
    assert data["scenario_name"] == "Job Interview"
    assert data["role_label"] == "Hiring Manager"
    assert data["theme"] == "interview"
    assert "introduce yourself" in data["opening_reply"].lower()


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
