from pathlib import Path

import httpx

from backend.app.config import PROJECT_ROOT, get_settings
from backend.app.services.spoken_text import sanitize_for_speech

PROMPTS_DIR = PROJECT_ROOT / "backend" / "app" / "prompts"
QWEN_CHAT_BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"

MOCK_REPLIES: dict[str, list[str]] = {
    "interview": [
        "Thanks for sharing. What was the biggest challenge in that experience?",
        "Interesting. Why do you think you'd be a good fit for our team?",
        "Could you give me a specific example of how you solved a difficult problem?",
    ],
    "ordering": [
        "Sure! Would you like that hot or iced?",
        "Got it. Anything else I can get for you today?",
        "Would you like to pay now or keep the tab open?",
    ],
    "meeting": [
        "Thanks. What's your top priority for next week?",
        "Any blockers the team should know about?",
        "Good point. Can you estimate when that will be done?",
    ],
    "custom": [
        "I see. Could you tell me a bit more about that?",
        "That makes sense. What would you like to do next?",
        "Good point. Is there anything else you need help with?",
    ],
}

MOCK_DEFAULT = "I see. Could you tell me a bit more about that?"


def _effective_llm_key() -> str:
    settings = get_settings()
    return (settings.llm_api_key or settings.asr_api_key or "").strip()


def _load_system_prompt(scenario_id: str) -> str:
    path = PROMPTS_DIR / f"{scenario_id}.txt"
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return (
        "You are an English conversation partner. "
        "Reply in 2-4 short spoken sentences (about 40-60 words)."
    )


def _load_teaching_style() -> str:
    path = PROMPTS_DIR / "teaching_style.txt"
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return ""


def _scene_context_block(scene_context: dict | None) -> str:
    if not scene_context:
        return ""
    label = scene_context.get("variant_label_en") or ""
    setting = scene_context.get("setting") or ""
    hint = scene_context.get("scene_hint") or scene_context.get("scene_hint_zh") or ""
    parts = [f"Current sub-setting: {label}."]
    if setting:
        parts.append(f"Details: {setting}")
    if hint:
        parts.append(f"Learner tip: {hint}")
    parts.append("Stay in this setting for the whole session.")
    return "\n".join(parts)


def _load_context_hint(context_type: str) -> str:
    path = PROMPTS_DIR / f"context_{context_type}.txt"
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return ""


def _context_material_block(context_material: dict | None) -> str:
    if not context_material:
        return ""
    excerpt = (context_material.get("excerpt") or "").strip()
    if not excerpt:
        return ""
    context_type = context_material.get("context_type") or ""
    hint = _load_context_hint(context_type)
    label = context_material.get("prompt_label") or hint
    parts: list[str] = []
    if label:
        parts.append(label)
    if hint and hint != label:
        parts.append(hint)
    parts.append(f"--- Uploaded material ({context_material.get('filename', 'file')}) ---")
    parts.append(excerpt)
    return "\n".join(parts)


def _build_messages(
    scenario_id: str,
    history: list[dict],
    scene_context: dict | None = None,
    context_material: dict | None = None,
) -> list[dict]:
    system_prompt = _load_system_prompt(scenario_id)
    teaching_style = _load_teaching_style()
    if teaching_style:
        system_prompt = f"{system_prompt}\n\n{teaching_style}"
    for block in (_scene_context_block(scene_context), _context_material_block(context_material)):
        if block:
            system_prompt = f"{system_prompt}\n\n{block}"
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    for item in history:
        role = item.get("role")
        text = item.get("text") or item.get("content") or ""
        if role in ("user", "assistant") and text:
            messages.append({"role": role, "content": text})
    return messages


def _mock_reply(scenario_id: str, history: list[dict]) -> str:
    replies = MOCK_REPLIES.get(scenario_id, [MOCK_DEFAULT])
    user_turns = sum(1 for m in history if m.get("role") == "user")
    return replies[user_turns % len(replies)]


async def reply_in_scenario(
    scenario_id: str,
    history: list[dict],
    scene_context: dict | None = None,
    context_material: dict | None = None,
) -> tuple[str, bool]:
    """
    Generate assistant reply for the scenario.
    Returns (reply_text, used_mock).
    """
    api_key = _effective_llm_key()
    if not api_key:
        return _mock_reply(scenario_id, history), True

    settings = get_settings()
    base_url = (settings.llm_base_url or QWEN_CHAT_BASE).rstrip("/")
    url = f"{base_url}/chat/completions"
    model = settings.llm_model or "qwen-turbo"

    payload = {
        "model": model,
        "messages": _build_messages(
            scenario_id,
            history,
            scene_context,
            context_material,
        ),
        "temperature": 0.55,
        "max_tokens": 180,
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        if response.is_error:
            preview = response.text[:300]
            raise httpx.HTTPStatusError(
                f"LLM {response.status_code}: {preview}",
                request=response.request,
                response=response,
            )
        body = response.json()

    try:
        text = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"Unexpected LLM response: {body}") from exc

    text = sanitize_for_speech((text or "").strip())
    if not text:
        raise ValueError("LLM returned an empty reply.")
    return text, False
