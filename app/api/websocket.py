import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.agent.core import agent

ws_router = APIRouter()

@ws_router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket.accept()
    session_id = agent.get_or_create_session(session_id)
    db = SessionLocal()

    async def ws_callback(data: dict):
        await websocket.send_json(data)

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            message = msg.get("message", "")
            result = await agent.process_message(message, session_id, db, ws_callback=ws_callback)
            await websocket.send_json({"type": "response", "data": result})
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        db.close()
