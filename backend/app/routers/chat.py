"""Chat endpoint — the conversational interface backed by the LangGraph agent."""
from __future__ import annotations

from fastapi import APIRouter

from app import schemas
from app.agent.graph import run_agent

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest):
    """Send a message to the AI agent and get a reply + tool-call trace.

    The trace lets the UI visualise which of the five LangGraph tools the agent
    invoked for the current turn — used directly in the demo video.
    """
    reply, tool_calls = run_agent(
        message=payload.message,
        thread_id=payload.thread_id,
        hcp_id=payload.hcp_id,
    )
    return schemas.ChatResponse(
        reply=reply, thread_id=payload.thread_id, tool_calls=tool_calls
    )
