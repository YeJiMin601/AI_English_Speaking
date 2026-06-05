from pydantic import BaseModel, Field


class Scenario(BaseModel):
    id: str
    name: str
    description: str
    role_label: str
    theme: str
    opening_preview: str = Field(
        description="Short preview of the scenario opening line.",
    )


class SessionStartRequest(BaseModel):
    scenario_id: str = Field(..., examples=["interview"])


class SessionStartResponse(BaseModel):
    session_id: str
    scenario_id: str
    scenario_name: str
    role_label: str
    theme: str
    opening_reply: str
    practice_hint: str


class SessionEndRequest(BaseModel):
    session_id: str


class DialogueResponse(BaseModel):
    session_id: str
    transcript: str
    assistant_reply: str = ""
    role_label: str = ""
    mock_asr: bool = Field(
        description="True when transcript comes from mock ASR (no cloud call)."
    )
    mock_llm: bool = Field(
        default=True,
        description="True when assistant reply comes from mock LLM.",
    )
    asr_engine: str = Field(
        default="mock",
        description="mock | qwen | whisper",
    )
