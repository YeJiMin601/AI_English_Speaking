import io

from fastapi.testclient import TestClient


def post_start_session(
    client: TestClient,
    scenario_id: str = "interview",
    mode: str = "turn",
    *,
    context_bytes: bytes | None = None,
    context_filename: str = "upload.txt",
):
    data = {"scenario_id": scenario_id, "mode": mode}
    files = None
    if context_bytes is not None:
        files = {
            "context_file": (context_filename, io.BytesIO(context_bytes), "text/plain"),
        }
    return client.post("/api/session/start", data=data, files=files)
