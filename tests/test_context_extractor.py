import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from backend.app.services import context_extractor

FIXTURES = Path(__file__).parent / "fixtures"


class _FakeUpload:
    def __init__(self, filename: str, data: bytes) -> None:
        self.filename = filename
        self._data = data

    async def read(self) -> bytes:
        return self._data


def test_extract_resume_txt():
    data = (FIXTURES / "sample_resume.txt").read_bytes()
    upload = _FakeUpload("resume.txt", data)
    result = asyncio.run(context_extractor.extract_context_material("interview", upload))
    assert result["context_type"] == "resume"
    assert result["filename"] == "resume.txt"
    assert "Python" in result["excerpt"]
    assert result["preview"]
    assert result["char_count"] <= context_extractor.MAX_CONTEXT_CHARS


def test_extract_rejects_unknown_scenario():
    upload = _FakeUpload("x.txt", b"hello")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(context_extractor.extract_context_material("unknown", upload))
    assert exc.value.status_code == 400


def test_extract_rejects_bad_extension():
    upload = _FakeUpload("menu.docx", b"data")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(context_extractor.extract_context_material("ordering", upload))
    assert exc.value.status_code == 400


def test_build_messages_includes_context():
    from backend.app.services import llm

    material = {
        "context_type": "resume",
        "excerpt": "Python developer at Acme Corp",
        "filename": "cv.txt",
        "prompt_label": "Use the resume.",
    }
    messages = llm._build_messages("interview", [], context_material=material)
    content = messages[0]["content"]
    assert "Python developer at Acme Corp" in content
    assert "cv.txt" in content
