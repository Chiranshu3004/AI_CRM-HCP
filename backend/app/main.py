"""FastAPI application entrypoint for the AI-First CRM — HCP module."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.tools import ALL_TOOLS
from app.config import get_settings
from app.database import init_db
from app.routers import assistant, chat, hcps, interactions

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure tables exist on startup (idempotent).
    init_db()
    yield


app = FastAPI(
    title="AI-First CRM — HCP Module",
    description=(
        "Backend for the HCP 'Log Interaction Screen'. Supports a structured "
        "form and a conversational chat interface powered by a LangGraph agent "
        "using Groq (gemma2-9b-it)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hcps.router)
app.include_router(interactions.router)
app.include_router(chat.router)
app.include_router(assistant.router)


@app.get("/api/health", tags=["meta"])
def health():
    """Health probe + capability report for reviewers."""
    return {
        "status": "ok",
        "llm_enabled": settings.llm_enabled,
        "model": settings.groq_model,
        "database": settings.resolved_database_url.split("://", 1)[0],
    }


@app.get("/api/agent/tools", tags=["meta"])
def list_agent_tools():
    """Expose the agent's tool catalogue (used by the UI to display the 5 tools)."""
    return [
        {"name": t.name, "description": (t.description or "").strip().split("\n")[0]}
        for t in ALL_TOOLS
    ]
