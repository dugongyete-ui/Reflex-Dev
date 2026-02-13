import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.database import SessionLocal
from app.agent.core import agent

logger = logging.getLogger(__name__)
ws_router = APIRouter()

@ws_router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket.accept()
    session_id = agent.get_or_create_session(session_id)
    db = SessionLocal()

    async def ws_callback(data: dict):
        try:
            await websocket.send_json(data)
        except Exception as e:
            logger.error(f"WebSocket send error: {e}")

    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                message = msg.get("message", "")
                if not message.strip():
                    await websocket.send_json({"type": "error", "data": "Pesan kosong"})
                    continue
                
                result = await agent.process_message(message, session_id, db, ws_callback=ws_callback)
                await websocket.send_json({
                    "type": "response",
                    "data": {
                        "response": result["response"],
                        "session_id": result["session_id"],
                        "actions": result.get("actions", [])
                    }
                })
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "data": "Format pesan tidak valid"})
            except Exception as e:
                logger.error(f"Message processing error: {e}")
                await websocket.send_json({"type": "error", "data": f"Terjadi kesalahan: {str(e)}"})
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        db.close()
