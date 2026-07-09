"""HCP endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/api/hcps", tags=["hcps"])


@router.get("", response_model=list[schemas.HCPRead])
def list_hcps(db: Session = Depends(get_db)):
    return crud.list_hcps(db)


@router.post("", response_model=schemas.HCPRead, status_code=201)
def create_hcp(payload: schemas.HCPCreate, db: Session = Depends(get_db)):
    return crud.create_hcp(db, payload)


@router.get("/{hcp_id}", response_model=schemas.HCPRead)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = crud.get_hcp(db, hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp


@router.get("/{hcp_id}/follow-ups", response_model=list[schemas.FollowUpRead])
def list_hcp_follow_ups(hcp_id: int, db: Session = Depends(get_db)):
    return crud.list_follow_ups(db, hcp_id=hcp_id)


@router.patch("/follow-ups/{follow_up_id}", response_model=schemas.FollowUpRead)
def update_follow_up(
    follow_up_id: int,
    payload: schemas.FollowUpUpdate,
    db: Session = Depends(get_db),
):
    """Reschedule (new due_date/task) or cancel/complete (status) a follow-up."""
    follow_up = crud.get_follow_up(db, follow_up_id)
    if not follow_up:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    return crud.update_follow_up(db, follow_up, payload.model_dump(exclude_unset=True))
