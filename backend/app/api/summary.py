from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/session", tags=["summary"])


@router.get("/{session_id}/summary")
def summary_placeholder(session_id: str) -> None:
    """Session summary will be implemented in a later PR."""
    raise HTTPException(
        status_code=501,
        detail=f"Summary for session '{session_id}' not implemented yet.",
    )
