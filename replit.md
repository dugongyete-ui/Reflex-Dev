# AI Development Platform

## Overview
A full-stack AI development platform built with FastAPI. Users interact with an AI assistant through a chat interface to build software projects autonomously. The AI can create files, execute shell commands, and manage a workspace.

## Recent Changes
- 2026-02-13: Initial build - transformed reflex-web project into AI platform
- Backend: FastAPI + SQLAlchemy + PostgreSQL
- Frontend: HTML/CSS/JS with WebSocket real-time updates
- Agent: Core engine with LLM integration (OpenAI) and tool integrations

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
│   │   ├── llm.py       # OpenAI LLM integration with streaming
│   │   └── tools.py     # Tool integrations (shell, filesystem)
│   └── api/
│       ├── routes.py    # REST API endpoints
│       └── websocket.py # WebSocket handler for real-time updates
├── static/              # Frontend static assets
│   ├── css/style.css    # Dark theme styling
│   └── js/app.js        # Frontend application logic
├── templates/
│   └── index.html       # Main SPA template
├── user_workspace/      # Sandboxed workspace for AI-generated files
└── run.py              # Application entry point (port 5000)
```

## Key Features
- **Chat Interface**: Send prompts, receive AI responses with markdown formatting
- **Workspace View**: File browser, terminal output, task tracking
- **Agent Core**: Parses AI responses for actions (file ops, shell commands)
- **Tool Integrations**: Sandboxed shell execution, file CRUD operations
- **Real-time Updates**: WebSocket for live action status and workspace changes
- **Database**: PostgreSQL for chat history, tasks, workspace state persistence

## Environment Variables
- `DATABASE_URL` - PostgreSQL connection string (auto-configured)
- `OPENAI_API_KEY` - OpenAI API key for LLM features (optional, runs in demo mode without it)
- `OPENAI_MODEL` - Model to use (default: gpt-4o-mini)
- `WORKSPACE_DIR` - Path for user workspace (default: /home/runner/workspace/user_workspace)

## Running
- Port: 5000 (required by Replit)
- Command: `python run.py`
- Framework: FastAPI + Uvicorn

## User Preferences
- Language: Indonesian (Bahasa Indonesia)
- Uses subagents for parallel task execution
