from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.schemas.session import ChatRequest, ChatResponse
from app.services.assistant import AssistantUnavailable, chat
from app.utils import store

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=ChatResponse)
async def assistant_chat(req: ChatRequest):
    """Send an empty `messages` list to get the AI explanation of the results."""
    result = store.get_result(req.session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Analyse a photo first.")
    if req.messages and req.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="The last message must be from the user.")

    try:
        reply = await run_in_threadpool(chat, result, [m.model_dump() for m in req.messages])
    except AssistantUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatResponse(reply=reply)
