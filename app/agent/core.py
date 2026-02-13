import json
import logging
import uuid
from typing import Optional
from sqlalchemy.orm import Session

from app.agent.llm import llm_client
from app.agent.tools import execute_tool, list_files
from app.models import ChatMessage, AgentTask, MessageRole, TaskStatus

logger = logging.getLogger(__name__)

class AgentCore:
    def __init__(self):
        self.active_sessions = {}
    
    def get_or_create_session(self, session_id: Optional[str] = None) -> str:
        if not session_id:
            session_id = str(uuid.uuid4())[:8]
        if session_id not in self.active_sessions:
            self.active_sessions[session_id] = {
                "messages": [],
                "tasks": [],
                "logs": [],
            }
        return session_id
    
    async def process_message(self, message: str, session_id: str, db: Session, ws_callback=None) -> dict:
        session = self.active_sessions.get(session_id, {"messages": [], "tasks": [], "logs": []})
        
        db_msg = ChatMessage(session_id=session_id, role=MessageRole.USER, content=message)
        db.add(db_msg)
        db.commit()
        
        session["messages"].append({"role": "user", "content": message})
        
        if ws_callback:
            await ws_callback({"type": "status", "data": "AI is thinking..."})
        
        response_text = await llm_client.chat(session["messages"])
        
        action_results = []
        try:
            parsed = json.loads(response_text)
            if isinstance(parsed, dict) and "action" in parsed:
                action_results = await self._execute_actions([parsed], session_id, db, ws_callback)
            elif isinstance(parsed, list):
                actions = [a for a in parsed if isinstance(a, dict) and "action" in a]
                if actions:
                    action_results = await self._execute_actions(actions, session_id, db, ws_callback)
        except (json.JSONDecodeError, TypeError):
            pass
        
        if action_results:
            results_text = "\n".join([
                f"Action: {r['action']} - {'Success' if r['result'].get('success') else 'Failed'}: {json.dumps(r['result'], default=str)[:500]}"
                for r in action_results
            ])
            
            session["messages"].append({"role": "assistant", "content": response_text})
            session["messages"].append({"role": "user", "content": f"Action results:\n{results_text}\n\nPlease summarize what was done."})
            
            summary = await llm_client.chat(session["messages"])
            final_response = summary
        else:
            final_response = response_text
        
        db_response = ChatMessage(session_id=session_id, role=MessageRole.ASSISTANT, content=final_response)
        db.add(db_response)
        db.commit()
        
        session["messages"].append({"role": "assistant", "content": final_response})
        self.active_sessions[session_id] = session
        
        return {
            "response": final_response,
            "session_id": session_id,
            "actions": action_results,
        }
    
    async def _execute_actions(self, actions: list, session_id: str, db: Session, ws_callback=None) -> list:
        results = []
        for action_data in actions:
            action = action_data.get("action", "")
            
            task = AgentTask(
                session_id=session_id,
                description=f"Execute {action}: {json.dumps(action_data, default=str)[:200]}",
                status=TaskStatus.IN_PROGRESS,
            )
            db.add(task)
            db.commit()
            
            if ws_callback:
                await ws_callback({"type": "action", "data": f"Executing: {action}"})
            
            try:
                if action == "shell":
                    result = await execute_tool("shell", command=action_data.get("command", ""))
                elif action == "write_file":
                    result = await execute_tool("write_file", path=action_data.get("path", ""), content=action_data.get("content", ""))
                elif action == "read_file":
                    result = await execute_tool("read_file", path=action_data.get("path", ""))
                elif action == "delete_file":
                    result = await execute_tool("delete_file", path=action_data.get("path", ""))
                elif action == "list_files":
                    result = await execute_tool("list_files", path=action_data.get("path", "."))
                else:
                    result = {"success": False, "error": f"Unknown action: {action}"}
                
                task.status = TaskStatus.COMPLETED if result.get("success") else TaskStatus.FAILED
                task.result = json.dumps(result, default=str)[:5000]
            except Exception as e:
                result = {"success": False, "error": str(e)}
                task.status = TaskStatus.FAILED
                task.result = str(e)
            
            db.commit()
            
            if ws_callback:
                await ws_callback({"type": "action_result", "data": {"action": action, "success": result.get("success", False)}})
            
            results.append({"action": action, "result": result})
        
        return results
    
    async def get_workspace_state(self, session_id: str) -> dict:
        files_result = await list_files(".")
        session = self.active_sessions.get(session_id, {"logs": [], "tasks": []})
        return {
            "files": files_result.get("files", []),
            "logs": session.get("logs", [])[-50:],
        }

agent = AgentCore()
