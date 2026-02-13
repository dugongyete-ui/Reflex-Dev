import json
import logging
import uuid
from typing import Optional, Callable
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
        
        if len(session["messages"]) > 20:
            session["messages"] = session["messages"][-20:]
        
        if ws_callback:
            await ws_callback({"type": "status", "data": "AI sedang berpikir..."})
        
        response_text = ""
        if ws_callback:
            async for chunk in llm_client.chat_stream(session["messages"]):
                response_text += chunk
                await ws_callback({"type": "stream", "data": chunk})
            await ws_callback({"type": "stream_end", "data": ""})
        else:
            response_text = await llm_client.chat(session["messages"])
        
        action_results = []
        try:
            clean_text = response_text.strip()
            if clean_text.startswith("```json"):
                clean_text = clean_text[7:]
            if clean_text.startswith("```"):
                clean_text = clean_text[3:]
            if clean_text.endswith("```"):
                clean_text = clean_text[:-3]
            clean_text = clean_text.strip()
            
            parsed = json.loads(clean_text)
            if isinstance(parsed, dict) and "action" in parsed:
                action_results = await self._execute_actions([parsed], session_id, db, ws_callback)
            elif isinstance(parsed, list):
                actions = [a for a in parsed if isinstance(a, dict) and "action" in a]
                if actions:
                    action_results = await self._execute_actions(actions, session_id, db, ws_callback)
        except (json.JSONDecodeError, TypeError):
            pass
        
        json_blocks = self._extract_json_blocks(response_text)
        if not action_results and json_blocks:
            all_actions = []
            for block in json_blocks:
                try:
                    parsed = json.loads(block)
                    if isinstance(parsed, dict) and "action" in parsed:
                        all_actions.append(parsed)
                    elif isinstance(parsed, list):
                        all_actions.extend([a for a in parsed if isinstance(a, dict) and "action" in a])
                except (json.JSONDecodeError, TypeError):
                    pass
            if all_actions:
                action_results = await self._execute_actions(all_actions, session_id, db, ws_callback)
        
        final_response = response_text
        
        if action_results:
            results_summary = []
            for r in action_results:
                status = "Berhasil" if r["result"].get("success") else "Gagal"
                results_summary.append(f"- {r['action']}: {status}")
            
            session["messages"].append({"role": "assistant", "content": response_text})
            summary_prompt = f"Berikut hasil eksekusi:\n" + "\n".join(results_summary) + "\n\nBerikan ringkasan singkat tentang apa yang telah dilakukan."
            session["messages"].append({"role": "user", "content": summary_prompt})
            
            summary = ""
            if ws_callback:
                await ws_callback({"type": "stream_start", "data": ""})
                async for chunk in llm_client.chat_stream(session["messages"]):
                    summary += chunk
                    await ws_callback({"type": "stream", "data": chunk})
                await ws_callback({"type": "stream_end", "data": ""})
            else:
                summary = await llm_client.chat(session["messages"])
            
            final_response = summary
            
            if ws_callback:
                files_result = await list_files(".")
                await ws_callback({"type": "workspace_update", "data": {"files": files_result.get("files", [])}})
        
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
    
    def _extract_json_blocks(self, text: str) -> list:
        blocks = []
        i = 0
        while i < len(text):
            if text[i] == '{':
                depth = 0
                start = i
                while i < len(text):
                    if text[i] == '{':
                        depth += 1
                    elif text[i] == '}':
                        depth -= 1
                        if depth == 0:
                            blocks.append(text[start:i+1])
                            break
                    i += 1
            elif text[i] == '[':
                depth = 0
                start = i
                while i < len(text):
                    if text[i] == '[':
                        depth += 1
                    elif text[i] == ']':
                        depth -= 1
                        if depth == 0:
                            blocks.append(text[start:i+1])
                            break
                    i += 1
            i += 1
        return blocks
    
    async def _execute_actions(self, actions: list, session_id: str, db: Session, ws_callback=None) -> list:
        results = []
        for action_data in actions:
            action = action_data.get("action", "")
            
            task = AgentTask(
                session_id=session_id,
                description=f"{action}: {json.dumps(action_data, default=str, ensure_ascii=False)[:200]}",
                status=TaskStatus.IN_PROGRESS,
            )
            db.add(task)
            db.commit()
            
            if ws_callback:
                task_info = {"action": action, "task_id": task.id}
                if action == "shell":
                    task_info["detail"] = action_data.get("command", "")
                elif action in ("write_file", "read_file", "delete_file"):
                    task_info["detail"] = action_data.get("path", "")
                elif action == "list_files":
                    task_info["detail"] = action_data.get("path", ".")
                await ws_callback({"type": "action", "data": task_info})
            
            try:
                kwargs = {k: v for k, v in action_data.items() if k != "action"}
                result = await execute_tool(action, **kwargs)
                
                task.status = TaskStatus.COMPLETED if result.get("success") else TaskStatus.FAILED
                task.result = json.dumps(result, default=str, ensure_ascii=False)[:5000]
            except Exception as e:
                result = {"success": False, "error": str(e)}
                task.status = TaskStatus.FAILED
                task.result = str(e)
            
            db.commit()
            
            if ws_callback:
                await ws_callback({
                    "type": "action_result",
                    "data": {
                        "action": action,
                        "task_id": task.id,
                        "success": result.get("success", False),
                        "detail": result.get("output", result.get("content", result.get("error", "")))[:500] if isinstance(result, dict) else str(result)[:500]
                    }
                })
            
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
