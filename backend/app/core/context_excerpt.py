"""Slim material excerpts for dialogue vs full storage for preview."""

from backend.app.core.upload_limits import DIALOGUE_EXCERPT_CHARS


def truncate_text(text: str, limit: int) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def dialogue_excerpt(context_material: dict | None) -> str:
    """Excerpt injected into per-turn dialogue system prompts."""
    if not context_material:
        return ""
    summary = (context_material.get("excerpt_summary") or "").strip()
    if summary:
        return summary
    return truncate_text(context_material.get("excerpt") or "", DIALOGUE_EXCERPT_CHARS)


def scene_excerpt(context_material: dict | None) -> str:
    """Excerpt for scene-opening LLM calls (custom_scene, etc.)."""
    return dialogue_excerpt(context_material)
