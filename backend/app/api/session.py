import base64
import logging

from fastapi import APIRouter, HTTPException, Request, UploadFile
from starlette.datastructures import UploadFile as StarletteUploadFile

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
from backend.app.services import context_extractor, context_scene, scene_opening, tts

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


def _append_context_to_scene_description(
    scene_description: str,
    context_material: dict | None,
) -> str:
    if not context_material:
        return scene_description
    label = context_material.get("label_zh") or "材料"
    filename = context_material.get("filename") or ""
    preview = context_material.get("preview") or ""
    line = f"已加载{label}：{filename}"
    if preview:
        line += f"（{preview}）"
    if scene_description:
        return f"{scene_description}\n{line}"
    return line


async def _parse_start_request(
    request: Request,
) -> tuple[str, str, UploadFile | None]:
    content_type = request.headers.get("content-type", "")
    context_file: UploadFile | None = None

    if "application/json" in content_type:
        payload = SessionStartRequest.model_validate(await request.json())
        return payload.scenario_id, payload.mode, None

    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        scenario_id = str(form.get("scenario_id") or "").strip()
        mode = str(form.get("mode") or "turn").strip()
        if not scenario_id:
            raise HTTPException(status_code=400, detail="scenario_id is required")
        raw_file = form.get("context_file")
        if isinstance(raw_file, StarletteUploadFile) and raw_file.filename:
            context_file = raw_file  # type: ignore[assignment]
        return scenario_id, mode, context_file

    raise HTTPException(
        status_code=415,
        detail="Use application/json or multipart/form-data for /api/session/start",
    )


@router.post("/start", response_model=SessionStartResponse)
async def start_session(request: Request) -> SessionStartResponse:
    scenario_id, mode, context_file = await _parse_start_request(request)

    scenario = get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {scenario_id}")

    session_mode = mode if mode in VALID_MODES else "turn"
    record = session_store.create(scenario_id=scenario.id, mode=session_mode)

    context_material: dict | None = None
    if context_file is not None and context_file.filename:
        context_material = await context_extractor.extract_context_material(
            scenario.id,
            context_file,
        )
        session_store.set_context_material(record.session_id, context_material)

    variant_id = ""
    variant_label = ""
    variant_label_zh = ""
    scene_hint = ""
    scene_description = ""
    mock_opening = False
    opening_audio_base64 = ""
    opening_audio_mime = "audio/mpeg"
    opening_reply = scenario.opening_reply

    derived_from_upload = bool(context_material)
    variant = None
    if context_material:
        variant, _ = await context_scene.derive_variant_from_context(scenario, context_material)
    elif session_mode == "realtime":
        variant = pick_variant(scenario.id)

    if variant is not None:
        scene_context, mock_opening = await scene_opening.generate_realtime_opening(
            scenario,
            variant,
            context_material=context_material,
            derived_from_upload=derived_from_upload,
        )
        scene_description = _append_context_to_scene_description(
            scene_context["scene_description_zh"],
            context_material,
        )
        scene_context["scene_description_zh"] = scene_description
        session_store.set_scene_context(record.session_id, scene_context)
        opening_reply = scene_context["opening_reply"]
        variant_id = scene_context["variant_id"]
        variant_label = scene_context["variant_label_en"]
        variant_label_zh = scene_context["variant_label_zh"]
        scene_hint = scene_context["scene_hint_zh"]
        if session_mode == "realtime":
            opening_audio_base64, opening_audio_mime = await _maybe_synthesize_opening(
                opening_reply
            )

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
        mode=session_mode,  # type: ignore[arg-type]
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
        context_loaded=bool(context_material),
        context_type=(context_material or {}).get("context_type", ""),
        context_filename=(context_material or {}).get("filename", ""),
        context_preview=(context_material or {}).get("preview", ""),
        extraction_method=(context_material or {}).get("extraction_method", ""),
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
