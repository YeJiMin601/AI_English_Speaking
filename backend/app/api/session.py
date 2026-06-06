import base64
import logging

from fastapi import APIRouter, HTTPException

from backend.app.core.scenario_catalog import get_scenario
from backend.app.core.scenario_variants import pick_variant
from backend.app.core.session_store import VALID_MODES, session_store
from backend.app.models.schemas import (
    SessionEndRequest,
    SessionStartRequest,
    SessionStartResponse,
    TranscriptResponse,
    TranscriptTurn,
)
from backend.app.services import scene_opening, tts

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/session", tags=["session"])


async def _maybe_synthesize_opening(text: str) -> tuple[str, str]:
    if not text.strip():
        return "", "audio/mpeg"
    try:
        audio_bytes, _, mime = await tts.synthesize(text)
        if audio_bytes:
            return base64.b64encode(audio_bytes).decode("ascii"), mime
    except Exception as exc:
        logger.warning("Opening TTS failed: %s", exc)
    return "", "audio/mpeg"


@router.post("/start", response_model=SessionStartResponse)
async def start_session(body: SessionStartRequest) -> SessionStartResponse:
    scenario = get_scenario(body.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {body.scenario_id}")

    mode = body.mode if body.mode in VALID_MODES else "turn"
    record = session_store.create(scenario_id=scenario.id, mode=mode)

    variant_id = ""
    variant_label = ""
    variant_label_zh = ""
    scene_hint = ""
    scene_description = ""
    mock_opening = False
    opening_audio_base64 = ""
    opening_audio_mime = "audio/mpeg"

    if mode == "realtime":
        variant = pick_variant(scenario.id)
        if variant is None:
            opening_reply = scenario.opening_reply
        else:
            scene_context, mock_opening = await scene_opening.generate_realtime_opening(
                scenario,
                variant,
            )
            session_store.set_scene_context(record.session_id, scene_context)
            opening_reply = scene_context["opening_reply"]
            variant_id = scene_context["variant_id"]
            variant_label = scene_context["variant_label_en"]
            variant_label_zh = scene_context["variant_label_zh"]
            scene_hint = scene_context["scene_hint_zh"]
            scene_description = scene_context["scene_description_zh"]
            opening_audio_base64, opening_audio_mime = await _maybe_synthesize_opening(
                opening_reply
            )
    else:
        opening_reply = scenario.opening_reply

    session_store.append_message(
        record.session_id,
        role="assistant",
        text=opening_reply,
        scenario_id=scenario.id,
        kind="opening",
        variant_id=variant_id or None,
    )

    return SessionStartResponse(
        session_id=record.session_id,
        scenario_id=scenario.id,
        scenario_name=scenario.name,
        role_label=scenario.role_label,
        theme=scenario.theme,
        mode=mode,
        opening_reply=opening_reply,
        practice_hint=scenario.practice_hint,
        variant_id=variant_id,
        variant_label=variant_label,
        variant_label_zh=variant_label_zh,
        scene_hint=scene_hint,
        scene_description=scene_description,
        mock_opening=mock_opening,
        opening_audio_base64=opening_audio_base64,
        opening_audio_mime=opening_audio_mime,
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
