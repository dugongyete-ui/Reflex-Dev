# Zenith AI - AI Development Platform

## Overview
A full-stack AI development platform built with FastAPI. Users interact with an intelligent AI assistant (powered by Groq/LLaMA 3.3 70B) through a modern chat interface to build software projects. The AI can create files, execute shell commands, and manage a workspace.

## Recent Changes
- 2026-02-13: Switched from OpenAI to Groq API (LLaMA 3.3 70B Versatile)
- 2026-02-13: Complete UI redesign - modern dark theme like kimi.com/z.ai
- 2026-02-13: Enhanced AI system prompt for fullstack development expertise
- 2026-02-13: Added markdown rendering, code syntax highlighting, streaming support
- 2026-02-13: Initial build - FastAPI + SQLAlchemy + PostgreSQL

## Architecture
```
workspace/
├── app/                  # Backend application
│   ├── main.py          # FastAPI entry point
│   ├── config.py        # Configuration (env vars)
│   ├── database.py      # SQLAlchemy + PostgreSQL
│   ├── models.py        # Database models (ChatMessage, AgentTask, WorkspaceFile)
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── agent/
│   │   ├── core.py      # Agent Core Engine - orchestrates AI actions
│   │   ├── llm.py       # Groq LLM integration (LLaMA 3.3 70B)
│   │   └── tools.py     # Tool integrations (shell, filesystem)
│   └── api/
│       ├── routes.py    # REST API endpoints
│       └── websocket.py # WebSocket handler for real-time updates
├── static/              # Frontend static assets
│   ├── css/style.css    # Modern dark theme (kimi.com-inspired)
│   └── js/app.js        # Frontend with markdown, syntax highlighting, streaming
├── templates/
│   └── index.html       # Main SPA template with CDN dependencies
├── user_workspace/      # Sandboxed workspace for AI-generated files
└── run.py              # Application entry point (port 5000)
```

## Key Features
- **Modern Chat UI**: Clean, centered chat interface with markdown rendering
- **Groq AI**: Powered by LLaMA 3.3 70B Versatile via Groq API
- **Code Highlighting**: Syntax highlighting with highlight.js
- **Streaming**: Real-time streaming responses via WebSocket
- **Agent Core**: Parses AI responses for actions (file ops, shell commands)
- **Tool Integrations**: Sandboxed shell execution, file CRUD operations
- **Database**: PostgreSQL for chat history, tasks, workspace state

## Environment Variables
- `DATABASE_URL` - PostgreSQL connection string (auto-configured)
- `GROQ_API_KEY` - Groq API key for LLM features (secret)
- `GROQ_MODEL` - Model to use (default: llama-3.3-70b-versatile)
- `WORKSPACE_DIR` - Path for user workspace

## Running
- Port: 5000 (required by Replit)
- Command: `python run.py`
- Framework: FastAPI + Uvicorn

## User Preferences
- Language: Indonesian (Bahasa Indonesia)
- Uses subagents for parallel task execution
- Prefers modern, clean UI design (kimi.com/z.ai style)
