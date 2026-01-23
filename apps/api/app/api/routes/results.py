from fastapi import APIRouter, HTTPException
from app.utils.store import RESULTS

router = APIRouter(prefix="/results", tags=["results"])

@router.get("/{session_id}")
def get_results(session_id: str):
    if session_id not in RESULTS:
        raise HTTPException(status_code=404, detail="No results for session_id")
    return RESULTS[session_id]
