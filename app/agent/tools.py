import os
import asyncio
import logging
import shutil
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

WORKSPACE_BASE = os.environ.get("WORKSPACE_DIR", "/home/runner/workspace/user_workspace")

def ensure_workspace():
    os.makedirs(WORKSPACE_BASE, exist_ok=True)

def safe_path(path: str) -> str:
    resolved = os.path.normpath(os.path.join(WORKSPACE_BASE, path))
    if not resolved.startswith(WORKSPACE_BASE):
        raise ValueError(f"Path traversal detected: {path}")
    return resolved

async def execute_shell(command: str, timeout: int = 30) -> dict:
    ensure_workspace()
    logger.info(f"Executing shell: {command}")
    try:
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=WORKSPACE_BASE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            process.kill()
            return {"success": False, "stdout": "", "stderr": "Command timed out", "exit_code": -1}
        
        return {
            "success": process.returncode == 0,
            "stdout": stdout.decode("utf-8", errors="replace")[:10000],
            "stderr": stderr.decode("utf-8", errors="replace")[:5000],
            "exit_code": process.returncode,
        }
    except Exception as e:
        logger.error(f"Shell error: {e}")
        return {"success": False, "stdout": "", "stderr": str(e), "exit_code": -1}

async def read_file(path: str) -> dict:
    try:
        full_path = safe_path(path)
        if not os.path.exists(full_path):
            return {"success": False, "content": "", "error": f"File not found: {path}"}
        with open(full_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return {"success": True, "content": content[:50000], "error": ""}
    except Exception as e:
        return {"success": False, "content": "", "error": str(e)}

async def write_file(path: str, content: str) -> dict:
    try:
        full_path = safe_path(path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        return {"success": True, "path": path, "error": ""}
    except Exception as e:
        return {"success": False, "path": path, "error": str(e)}

async def delete_file(path: str) -> dict:
    try:
        full_path = safe_path(path)
        if os.path.isdir(full_path):
            shutil.rmtree(full_path)
        elif os.path.exists(full_path):
            os.remove(full_path)
        else:
            return {"success": False, "error": f"Path not found: {path}"}
        return {"success": True, "error": ""}
    except Exception as e:
        return {"success": False, "error": str(e)}

async def list_files(path: str = ".") -> dict:
    try:
        full_path = safe_path(path)
        ensure_workspace()
        if not os.path.exists(full_path):
            return {"success": True, "files": [], "error": ""}
        
        files = []
        for item in sorted(os.listdir(full_path)):
            item_path = os.path.join(full_path, item)
            rel_path = os.path.relpath(item_path, WORKSPACE_BASE)
            is_dir = os.path.isdir(item_path)
            size = os.path.getsize(item_path) if not is_dir else None
            files.append({
                "name": item,
                "path": rel_path,
                "is_dir": is_dir,
                "size": size,
            })
        return {"success": True, "files": files, "error": ""}
    except Exception as e:
        return {"success": False, "files": [], "error": str(e)}

TOOL_MAP = {
    "shell": execute_shell,
    "read_file": read_file,
    "write_file": write_file,
    "delete_file": delete_file,
    "list_files": list_files,
}

async def execute_tool(action: str, **kwargs) -> dict:
    tool_func = TOOL_MAP.get(action)
    if not tool_func:
        return {"success": False, "error": f"Unknown tool: {action}"}
    return await tool_func(**kwargs)
