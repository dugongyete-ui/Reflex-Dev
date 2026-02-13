from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.agent.core import agent

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, db: Session = Depends(get_db)):
    session_id = agent.get_or_create_session(req.session_id)
    result = await agent.process_message(req.message, session_id, db)
    return ChatResponse(response=result["response"], session_id=result["session_id"])

@router.get("/workspace/{session_id}")
async def workspace_state(session_id: str):
    state = await agent.get_workspace_state(session_id)
    return state

@router.get("/health")
async def health():
    return {"status": "ok"}
