from fastapi import APIRouter, HTTPException, Response

from app.schemas.session import AnalyseResponse
from app.utils import store

router = APIRouter(prefix="/results", tags=["results"])


@router.get("/{session_id}", response_model=AnalyseResponse)
def get_results(session_id: str):
    result = store.get_result(session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No results for this session (they may have expired).")
    return result


@router.delete("/{session_id}", status_code=204)
def delete_results(session_id: str):
    """Delete a session and its result. The user's right to erase her data."""
    if not store.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return Response(status_code=204)
