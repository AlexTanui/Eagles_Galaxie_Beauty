from fastapi import APIRouter

from app.schemas.session import SessionCreateResponse
from app.utils import store

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionCreateResponse)
def create_session():
    return SessionCreateResponse(session_id=store.create_session())
