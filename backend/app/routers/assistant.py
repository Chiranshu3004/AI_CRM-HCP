"""General-purpose AI Assistant endpoints.

Unlike the CRM chat agent (which is tied to an HCP and uses tools), this is a
free-form assistant the rep can use at any time — even when no doctor is
available. Every message is persisted so the conversation history can be shown
grouped by day in the UI.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud, schemas
from app.agent.llm import run_general_assistant
from app.database import get_db

router = APIRouter(prefix="/api/assistant", tags=["assistant"])

# How many recent messages to feed back to the model as context.
_CONTEXT_WINDOW = 16


@router.get("/history", response_model=list[schemas.AssistantMessageRead])
def history(db: Session = Depends(get_db)):
    """Return the full assistant conversation (oldest first) for day-wise display."""
    return crud.list_assistant_messages(db)


@router.post("", response_model=schemas.AssistantReply)
def ask(payload: schemas.AssistantRequest, db: Session = Depends(get_db)):
    """Send a message to the general AI assistant and persist both turns."""
    prior = crud.list_assistant_messages(db)[-_CONTEXT_WINDOW:]
    context = [{"role": m.role, "content": m.content} for m in prior]

    user_message = crud.add_assistant_message(db, "user", payload.message)
    reply = run_general_assistant(context, payload.message)
    assistant_message = crud.add_assistant_message(db, "assistant", reply)

    return schemas.AssistantReply(
        reply=reply,
        user_message=user_message,
        assistant_message=assistant_message,
    )


@router.delete("/history")
def clear(db: Session = Depends(get_db)):
    """Clear the entire assistant conversation history."""
    crud.clear_assistant_messages(db)
    return {"status": "cleared"}
