from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.agent.core import agent
from app.agent.llm import llm_client
from app.agent.tools import read_file

router = APIRouter()

@router.post("/chat")
async def chat(req: ChatRequest, db: Session = Depends(get_db)):
    session_id = agent.get_or_create_session(req.session_id)
    try:
        result = await agent.process_message(req.message, session_id, db)
        return {"response": result["response"], "session_id": result["session_id"], "actions": result.get("actions", [])}
    except Exception as e:
        return {"response": f"Terjadi kesalahan: {str(e)}", "session_id": session_id, "error": str(e)}

@router.get("/workspace/files")
async def workspace_files(session_id: str = Query("")):
    from app.agent.tools import list_files
    result = await list_files(".")
    return result

@router.get("/workspace/file")
async def workspace_file(path: str = Query(""), session_id: str = Query("")):
    result = await read_file(path)
    return result

@router.get("/workspace/state/{session_id}")
async def workspace_state(session_id: str):
    state = await agent.get_workspace_state(session_id)
    return state

@router.get("/status")
async def status():
    return {
        "status": "ok",
        "llm_configured": llm_client.is_configured(),
        "model": "Groq LLaMA 3.3 70B" if llm_client.is_configured() else "Demo Mode",
    }

@router.get("/health")
async def health():
    return {"status": "ok"}
