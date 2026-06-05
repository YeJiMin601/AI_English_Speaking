from fastapi import APIRouter, HTTPException

from backend.app.core.scenario_catalog import get_scenario
from backend.app.core.session_store import VALID_MODES, session_store
from backend.app.models.schemas import (
    SessionEndRequest,
    SessionStartRequest,
    SessionStartResponse,
    TranscriptResponse,
    TranscriptTurn,
)

router = APIRouter(prefix="/session", tags=["session"])


@router.post("/start", response_model=SessionStartResponse)
def start_session(body: SessionStartRequest) -> SessionStartResponse:
    scenario = get_scenario(body.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {body.scenario_id}")

    mode = body.mode if body.mode in VALID_MODES else "turn"
    record = session_store.create(scenario_id=scenario.id, mode=mode)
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
        mode=mode,
        opening_reply=scenario.opening_reply,
        practice_hint=scenario.practice_hint,
    )


@router.get("/{session_id}/transcript", response_model=TranscriptResponse)
def get_session_transcript(session_id: str) -> TranscriptResponse:
    record = session_store.get(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Session not found")

    scenario = get_scenario(record.scenario_id)
    scenario_name = scenario.name if scenario else record.scenario_id
    role_label = scenario.role_label if scenario else "Assistant"

    turns = [
        TranscriptTurn(
            role=item["role"],
            text=item["text"],
            at=item.get("at", ""),
            kind=item.get("kind"),
        )
        for item in session_store.get_transcript(session_id)
    ]

    return TranscriptResponse(
        session_id=session_id,
        scenario_id=record.scenario_id,
        scenario_name=scenario_name,
        role_label=role_label,
        mode=record.mode,  # type: ignore[arg-type]
        turns=turns,
    )


@router.post("/end")
def end_session(body: SessionEndRequest) -> dict:
    if not session_store.end(body.session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": body.session_id, "status": "ended"}
