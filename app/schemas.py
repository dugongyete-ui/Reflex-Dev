from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str
    task_id: Optional[int] = None

class FileInfo(BaseModel):
    name: str
    path: str
    is_dir: bool
    size: Optional[int] = None

class TaskInfo(BaseModel):
    id: int
    description: str
    status: str
    result: Optional[str] = None
    logs: List[str] = []

class WorkspaceState(BaseModel):
    files: List[FileInfo] = []
    tasks: List[TaskInfo] = []
    logs: List[str] = []
