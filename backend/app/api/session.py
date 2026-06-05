from fastapi import APIRouter, HTTPException

from backend.app.core.scenario_catalog import get_scenario
from backend.app.core.session_store import session_store
from backend.app.models.schemas import SessionEndRequest, SessionStartRequest, SessionStartResponse

router = APIRouter(prefix="/session", tags=["session"])


@router.post("/start", response_model=SessionStartResponse)
def start_session(body: SessionStartRequest) -> SessionStartResponse:
    scenario = get_scenario(body.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {body.scenario_id}")

    record = session_store.create(scenario_id=scenario.id)
    session_store.append_message(
        record.session_id,
        role="assistant",
        text=scenario.opening_reply,
        scenario_id=scenario.id,
        kind="opening",
    )

    return SessionStartResponse(
        session_id=record.session_id,
        scenario_id=scenario.id,
        scenario_name=scenario.name,
        role_label=scenario.role_label,
        theme=scenario.theme,
        opening_reply=scenario.opening_reply,
        practice_hint=scenario.practice_hint,
    )


@router.post("/end")
def end_session(body: SessionEndRequest) -> dict:
    if not session_store.end(body.session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": body.session_id, "status": "ended"}
