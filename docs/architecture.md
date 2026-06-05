# Architecture (scaffold)

## One-process layout

```text
Browser  →  http://127.0.0.1:8000
              ├── /              → frontend/ (static HTML + JS)
              └── /api/*         → FastAPI routers
```

## Current data flow (PR2)

```text
User speech → POST /api/dialogue → ASR (mock or Whisper) → transcript → chat UI
```

## Planned (PR3+)

```text
transcript → LLM (scenario prompt + history) → TTS → UI
                    ↓
              correction panel + session summary
```

## Directory roles

| Path | Role |
|------|------|
| `backend/app/api/` | HTTP contracts |
| `backend/app/services/` | ASR / LLM / TTS vendors |
| `backend/app/prompts/` | Scenario and corrector templates |
| `frontend/` | Recording UI and chat display |
