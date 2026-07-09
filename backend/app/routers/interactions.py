"""Interaction endpoints — powers the structured "Log Interaction" form."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import crud, schemas
from app.agent.llm import extract_interaction_insights
from app.database import get_db

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("", response_model=list[schemas.InteractionRead])
def list_interactions(
    hcp_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return crud.list_interactions(db, hcp_id=hcp_id)


@router.post("", response_model=schemas.InteractionRead, status_code=201)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """Create an interaction from the structured form.

    When ``enrich_with_ai`` is true and notes are present, the LLM generates a
    summary and extracts sentiment / topics / products / samples / next steps.
    """
    hcp = crud.get_hcp(db, payload.hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    data = payload.model_dump(exclude={"enrich_with_ai"})

    if payload.enrich_with_ai and payload.notes:
        insights = extract_interaction_insights(payload.notes)
        data.update(
            summary=insights["summary"],
            sentiment=insights["sentiment"],
            key_topics=insights["key_topics"],
            # Merge AI-extracted products/samples with any the rep already typed.
            products_discussed=payload.products_discussed or insights["products_discussed"],
            samples_dropped=payload.samples_dropped or insights["samples_dropped"],
            next_steps=payload.next_steps or insights["next_steps"],
        )
    data.setdefault("interaction_date", payload.interaction_date or date.today())
    data["status"] = "logged"

    return crud.create_interaction(db, data)


@router.get("/{interaction_id}", response_model=schemas.InteractionRead)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    record = crud.get_interaction(db, interaction_id)
    if not record:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return record


@router.patch("/{interaction_id}", response_model=schemas.InteractionRead)
def update_interaction(
    interaction_id: int,
    payload: schemas.InteractionUpdate,
    db: Session = Depends(get_db),
):
    record = crud.get_interaction(db, interaction_id)
    if not record:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return crud.update_interaction(db, record, payload.model_dump(exclude_unset=True))
