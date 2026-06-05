from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.app.api import dialogue, health, scenarios, session, summary
from backend.app.config import PROJECT_ROOT, get_settings

FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings.cache_clear()
    settings = get_settings()
    app.state.mock_mode = settings.mock_mode
    yield


app = FastAPI(
    title="AI English Speaking Coach",
    description="Scenario-based English speaking practice (scaffold).",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router, prefix="/api")
app.include_router(scenarios.router, prefix="/api")
app.include_router(session.router, prefix="/api")
app.include_router(dialogue.router, prefix="/api")
app.include_router(summary.router, prefix="/api")


if FRONTEND_DIR.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=str(FRONTEND_DIR), html=True),
        name="frontend",
    )
