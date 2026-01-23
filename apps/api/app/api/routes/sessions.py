import uuid
from fastapi import APIRouter
from app.schemas.session import SessionCreateResponse
from app.utils.store import SESSIONS

router = APIRouter(prefix="/sessions", tags=["sessions"])

@router.post("", response_model=SessionCreateResponse)
def create_session():
    session_id = str(uuid.uuid4())
    SESSIONS[session_id] = {"status": "CREATED"}
    return SessionCreateResponse(session_id=session_id)
