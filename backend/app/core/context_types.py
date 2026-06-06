"""Per-scenario upload types for PR-04c context materials."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScenarioContextSpec:
    context_type: str
    label_zh: str
    hint_zh: str
    accept_extensions: tuple[str, ...]


SCENARIO_CONTEXT_SPECS: dict[str, ScenarioContextSpec] = {
    "interview": ScenarioContextSpec(
        context_type="resume",
        label_zh="简历",
        hint_zh="上传 PDF 或 TXT 简历，AI 将围绕你的经历提问。",
        accept_extensions=(".txt", ".md", ".pdf"),
    ),
    "ordering": ScenarioContextSpec(
        context_type="menu",
        label_zh="菜单",
        hint_zh="上传 PDF 或 TXT 菜单，AI 将引导你按菜单点餐。",
        accept_extensions=(".txt", ".md", ".pdf"),
    ),
    "meeting": ScenarioContextSpec(
        context_type="slides",
        label_zh="会议材料",
        hint_zh="上传 PDF 或 TXT 会议材料（PPT 可先导出为 PDF），AI 将围绕议题讨论。",
        accept_extensions=(".txt", ".md", ".pdf"),
    ),
}


def get_context_spec(scenario_id: str) -> ScenarioContextSpec | None:
    return SCENARIO_CONTEXT_SPECS.get(scenario_id)
