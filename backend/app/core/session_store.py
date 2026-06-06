import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


VALID_MODES = frozenset({"turn", "realtime"})


@dataclass
class SessionRecord:
    session_id: str
    scenario_id: str
    mode: str = "turn"
    scene_context: dict | None = None
    context_material: dict | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: datetime | None = None
    messages: list[dict] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, SessionRecord] = {}

    def create(self, scenario_id: str, mode: str = "turn") -> SessionRecord:
        session_id = str(uuid.uuid4())
        record = SessionRecord(session_id=session_id, scenario_id=scenario_id, mode=mode)
        self._sessions[session_id] = record
        return record

    def get(self, session_id: str) -> SessionRecord | None:
        return self._sessions.get(session_id)

    def set_scene_context(self, session_id: str, scene_context: dict) -> bool:
        record = self._sessions.get(session_id)
        if record is None:
            return False
        record.scene_context = scene_context
        return True

    def set_context_material(self, session_id: str, context_material: dict) -> bool:
        record = self._sessions.get(session_id)
        if record is None:
            return False
        record.context_material = context_material
        return True

    def end(self, session_id: str) -> bool:
        record = self._sessions.get(session_id)
        if record is None:
            return False
        record.ended_at = datetime.now(timezone.utc)
        return True

    def append_message(self, session_id: str, role: str, text: str, **extra: object) -> bool:
        record = self._sessions.get(session_id)
        if record is None:
            return False
        entry: dict = {
            "role": role,
            "text": text,
            "at": datetime.now(timezone.utc).isoformat(),
        }
        entry.update(extra)
        record.messages.append(entry)
        return True

    def get_dialogue_history(self, session_id: str, limit: int = 20) -> list[dict]:
        record = self._sessions.get(session_id)
        if record is None:
            return []
        history: list[dict] = []
        for msg in record.messages:
            if msg.get("role") in ("user", "assistant"):
                history.append({"role": msg["role"], "text": msg["text"]})
        return history[-limit:]

    def get_transcript(self, session_id: str) -> list[dict]:
        record = self._sessions.get(session_id)
        if record is None:
            return []
        turns: list[dict] = []
        for msg in record.messages:
            if msg.get("role") not in ("user", "assistant"):
                continue
            turns.append(
                {
                    "role": msg["role"],
                    "text": msg.get("text", ""),
                    "at": msg.get("at", ""),
                    "kind": msg.get("kind"),
                }
            )
        return turns


session_store = SessionStore()
