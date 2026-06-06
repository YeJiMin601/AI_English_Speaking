"""Extract text from uploaded TXT/MD/PDF for LLM context injection."""

import io
from pathlib import Path

from fastapi import HTTPException, UploadFile

from backend.app.core.context_types import ScenarioContextSpec, get_context_spec

MAX_CONTEXT_CHARS = 3500
MAX_FILE_BYTES = 5 * 1024 * 1024
PREVIEW_CHARS = 120

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}


def _normalize_extension(filename: str) -> str:
    return Path(filename or "").suffix.lower()


def _extract_pdf_text(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise HTTPException(
            status_code=500,
            detail="PDF support not installed (pypdf).",
        ) from exc

    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text.strip())
    return "\n\n".join(parts)


def _extract_text_bytes(data: bytes, filename: str) -> str:
    ext = _normalize_extension(filename)
    if ext in (".txt", ".md"):
        for encoding in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise HTTPException(status_code=400, detail="Could not decode text file.")
    if ext == ".pdf":
        return _extract_pdf_text(data)
    raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")


def _truncate(text: str, limit: int = MAX_CONTEXT_CHARS) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def _preview(text: str, limit: int = PREVIEW_CHARS) -> str:
    one_line = " ".join((text or "").split())
    if len(one_line) <= limit:
        return one_line
    return one_line[: limit - 3] + "..."


def _prompt_label(spec: ScenarioContextSpec) -> str:
    if spec.context_type == "resume":
        return (
            "Use the candidate resume below. Ask relevant interview questions "
            "and reference real details. Do not invent experiences not in the resume."
        )
    if spec.context_type == "menu":
        return (
            "Use the restaurant menu below. Guide ordering using actual item names "
            "and prices when available. Do not invent dishes not on the menu."
        )
    return (
        "Use the meeting materials below. Ask status questions and discuss topics "
        "that appear in the slides/document. Stay aligned with the material."
    )


async def extract_context_material(
    scenario_id: str,
    upload: UploadFile,
) -> dict:
    spec = get_context_spec(scenario_id)
    if spec is None:
        raise HTTPException(status_code=400, detail=f"No context upload for scenario: {scenario_id}")

    filename = upload.filename or "upload"
    ext = _normalize_extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    data = await upload.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 5 MB).")

    raw_text = _extract_text_bytes(data, filename)
    if not raw_text.strip():
        raise HTTPException(status_code=400, detail="No readable text found in the file.")

    excerpt = _truncate(raw_text)
    return {
        "context_type": spec.context_type,
        "label_zh": spec.label_zh,
        "filename": filename,
        "char_count": len(excerpt),
        "preview": _preview(excerpt),
        "excerpt": excerpt,
        "prompt_label": _prompt_label(spec),
    }
