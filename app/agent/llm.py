import os
import json
import logging
from typing import AsyncGenerator, Optional
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an AI development assistant that helps users build software projects. 
You can execute shell commands, read/write files, and manage a workspace.

When the user asks you to do something, analyze the request and respond with actions to take.
Format your response as JSON when you need to perform actions:

For file operations:
{"action": "write_file", "path": "filename.py", "content": "file content here"}
{"action": "read_file", "path": "filename.py"}
{"action": "delete_file", "path": "filename.py"}

For shell commands:
{"action": "shell", "command": "pip install flask"}

For listing files:
{"action": "list_files", "path": "."}

When you don't need to perform an action, just respond with plain text.
You can chain multiple actions by returning a JSON array of actions.

Always explain what you're doing before and after executing actions."""

class LLMClient:
    def __init__(self):
        api_key = os.environ.get("OPENAI_API_KEY", "")
        self.client = AsyncOpenAI(api_key=api_key) if api_key else None
        self.model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    
    def is_configured(self) -> bool:
        return self.client is not None and bool(os.environ.get("OPENAI_API_KEY", ""))
    
    async def chat(self, messages: list[dict], stream: bool = False) -> str:
        if not self.is_configured():
            return self._simulate_response(messages)
        
        try:
            full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=0.7,
                max_tokens=4096,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return f"Error communicating with AI: {str(e)}"
    
    async def chat_stream(self, messages: list[dict]) -> AsyncGenerator[str, None]:
        if not self.is_configured():
            response = self._simulate_response(messages)
            for word in response.split(" "):
                yield word + " "
            return
        
        try:
            full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=0.7,
                max_tokens=4096,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"LLM stream error: {e}")
            yield f"Error: {str(e)}"
    
    def _simulate_response(self, messages: list[dict]) -> str:
        last_msg = messages[-1]["content"] if messages else ""
        lower = last_msg.lower()
        
        if any(w in lower for w in ["buat", "create", "make", "build"]):
            if any(w in lower for w in ["file", "berkas"]):
                return json.dumps({
                    "action": "write_file",
                    "path": "example.py",
                    "content": "# Created by AI Agent\nprint('Hello, World!')"
                })
            return "I understand you want to create something. Please provide more details about what you'd like to build, and I'll help you with the code and file structure."
        
        if any(w in lower for w in ["run", "jalankan", "execute"]):
            return "I can help you run commands. Please specify the command you'd like to execute, and I'll run it in the workspace shell."
        
        if any(w in lower for w in ["list", "show", "tampilkan", "lihat"]):
            return json.dumps({"action": "list_files", "path": "."})
        
        return "I'm your AI development assistant. I can help you:\n\n1. **Create files** - Write code and create project files\n2. **Run commands** - Execute shell commands\n3. **Manage workspace** - Read, edit, and organize files\n4. **Build projects** - Help you develop complete applications\n\nWhat would you like me to help you with?\n\n*Note: For full AI capabilities, configure your OpenAI API key.*"

llm_client = LLMClient()
