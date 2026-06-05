from fastapi import APIRouter

from backend.app.core.scenario_catalog import list_scenarios
from backend.app.models.schemas import Scenario

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("", response_model=list[Scenario])
def list_scenario_api() -> list[Scenario]:
    return [
        Scenario(
            id=s.id,
            name=s.name,
            description=s.description,
            role_label=s.role_label,
            theme=s.theme,
            opening_preview=s.opening_reply[:80] + ("…" if len(s.opening_reply) > 80 else ""),
        )
        for s in list_scenarios()
    ]
