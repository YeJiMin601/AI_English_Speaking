import json
import re

import httpx

from backend.app.config import get_settings
from backend.app.core.scenario_catalog import ScenarioConfig
from backend.app.core.scenario_variants import ScenarioVariant
from backend.app.services.llm import QWEN_CHAT_BASE, _effective_llm_key

# Spoken lines only — no venue/setting exposition (environment goes in scene_description_zh).
MOCK_OPENINGS: dict[tuple[str, str], tuple[str, str]] = {
    ("ordering", "cafe"): (
        "Hi! What would you like to have today?",
        "礼貌点餐，可询问推荐或大小杯。",
    ),
    ("ordering", "cantonese"): (
        "Good evening! Are you ready to order, or would you like to see the menu first?",
        "可点茶点或正餐，询问招牌菜。",
    ),
    ("ordering", "italian"): (
        "Hello! Would you like to start with drinks, or are you ready to order?",
        "可询问意面、披萨或今日推荐。",
    ),
    ("ordering", "steakhouse"): (
        "Good evening! How would you like your steak cooked this evening?",
        "可询问熟度、配菜和酱汁。",
    ),
    ("ordering", "sushi"): (
        "Welcome! Would you like the chef's selection or to order piece by piece?",
        "可点套餐或单点寿司。",
    ),
    ("interview", "tech_startup"): (
        "Thanks for joining us today. Could you briefly introduce yourself?",
        "结合技术项目经历回答。",
    ),
    ("interview", "finance"): (
        "Hello. What attracted you to this role, and why our company?",
        "突出分析与团队合作经历。",
    ),
    ("interview", "retail"): (
        "Thanks for coming in. Tell me about a time you solved a customer problem.",
        "用具体例子说明你的处理方式。",
    ),
    ("interview", "remote_first"): (
        "Hi! How do you stay focused and communicate when working remotely?",
        "谈谈远程协作习惯与自驱力。",
    ),
    ("meeting", "sprint_review"): (
        "Morning. What did you finish this sprint, and what's still open?",
        "简洁汇报完成项与阻塞。",
    ),
    ("meeting", "client_sync"): (
        "Thanks for joining. What's the latest on your deliverables?",
        "说明进度、风险与下一步。",
    ),
    ("meeting", "incident_review"): (
        "Let's begin. What happened, and what was the root cause?",
        "客观描述经过与改进计划。",
    ),
    ("meeting", "planning"): (
        "Welcome. What are your top priorities for next quarter?",
        "列出优先级与所需支持。",
    ),
}


def _load_opening_prompt() -> str:
    from backend.app.config import PROJECT_ROOT

    path = PROJECT_ROOT / "backend" / "app" / "prompts" / "scene_opening.txt"
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return "Generate opening_reply and scene_hint_zh as JSON."


def compose_scene_description(
    variant: ScenarioVariant,
    scene_hint_zh: str = "",
    practice_hint: str = "",
) -> str:
    lines = [
        f"{variant.label_zh}（{variant.label_en}）",
        variant.setting_zh,
    ]
    if scene_hint_zh and scene_hint_zh not in variant.setting_zh:
        lines.append(scene_hint_zh)
    if practice_hint:
        lines.append(f"练习提示：{practice_hint}")
    return "\n".join(lines)


def _mock_opening(
    scenario: ScenarioConfig,
    variant: ScenarioVariant,
    *,
    derived_from_upload: bool = False,
) -> dict:
    opening, hint = MOCK_OPENINGS.get(
        (scenario.id, variant.id),
        (
            "Thanks for joining. Could you walk me through your background?",
            "请结合上传材料中的经历用英语回答。",
        )
        if derived_from_upload
        else (
            "Hello! How can I help you today?",
            "请用英语自然对话。",
        ),
    )
    return _build_scene_context(
        scenario,
        variant,
        opening,
        hint,
        derived_from_upload=derived_from_upload,
    )


def _build_scene_context(
    scenario: ScenarioConfig,
    variant: ScenarioVariant,
    opening_reply: str,
    scene_hint_zh: str,
    *,
    derived_from_upload: bool = False,
) -> dict:
    scene_description_zh = compose_scene_description(
        variant,
        scene_hint_zh=scene_hint_zh,
        practice_hint=scenario.practice_hint,
    )
    return {
        "variant_id": variant.id,
        "variant_label_en": variant.label_en,
        "variant_label_zh": variant.label_zh,
        "setting": variant.setting,
        "setting_zh": variant.setting_zh,
        "scene_hint_zh": scene_hint_zh,
        "scene_description_zh": scene_description_zh,
        "opening_reply": opening_reply.strip(),
        "role_label": scenario.role_label,
        "derived_from_upload": derived_from_upload,
    }


def _parse_opening_json(raw: str) -> dict[str, str]:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            text = text[start : end + 1]

    data = json.loads(text)
    opening = (data.get("opening_reply") or "").strip()
    hint = (data.get("scene_hint_zh") or "").strip()
    if not opening:
        raise ValueError("opening_reply missing from LLM JSON")
    return {"opening_reply": opening, "scene_hint_zh": hint}


async def generate_realtime_opening(
    scenario: ScenarioConfig,
    variant: ScenarioVariant,
    context_material: dict | None = None,
    *,
    derived_from_upload: bool = False,
) -> tuple[dict, bool]:
    """
    Build scene_context for a realtime session opening.
    Returns (scene_context dict, used_mock).
    """
    api_key = _effective_llm_key()
    if not api_key:
        return _mock_opening(scenario, variant, derived_from_upload=derived_from_upload), True

    settings = get_settings()
    base_url = (settings.llm_base_url or QWEN_CHAT_BASE).rstrip("/")
    url = f"{base_url}/chat/completions"
    model = settings.llm_model or "qwen-turbo"

    user_prompt = (
        f"Scenario: {scenario.name}\n"
        f"Assistant role: {scenario.role_label}\n"
        f"Sub-setting (for screen display only, do NOT put in opening_reply): "
        f"{variant.label_en} — {variant.setting}\n"
        f"Learner practice focus: {scenario.practice_hint}\n"
        "Remember: opening_reply is spoken dialogue only; no environment description."
    )
    if derived_from_upload:
        user_prompt += (
            "\n\nThis sub-setting was derived from the learner's uploaded material. "
            "Keep opening_reply and scene_hint_zh aligned with that specific setting."
        )
    elif context_material and context_material.get("excerpt"):
        user_prompt += (
            f"\n\nUploaded {context_material.get('label_zh', 'material')} "
            f"({context_material.get('filename', 'file')}). "
            "Reference it in scene_hint_zh and tailor opening_reply when natural.\n"
            f"{context_material['excerpt'][:1200]}"
        )

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _load_opening_prompt()},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 180,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        if response.is_error:
            return _mock_opening(scenario, variant, derived_from_upload=derived_from_upload), True
        body = response.json()

    try:
        content = body["choices"][0]["message"]["content"]
        parsed = _parse_opening_json(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValueError):
        return _mock_opening(scenario, variant, derived_from_upload=derived_from_upload), True

    return _build_scene_context(
        scenario,
        variant,
        parsed["opening_reply"],
        parsed["scene_hint_zh"],
        derived_from_upload=derived_from_upload,
    ), False
