import os

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./app.db")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
WORKSPACE_DIR = os.environ.get("WORKSPACE_DIR", "/home/runner/workspace/user_workspace")
APP_HOST = "0.0.0.0"
APP_PORT = 5000
