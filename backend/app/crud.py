"""Database access helpers (CRUD) used by both the REST routers and the agent tools."""
from __future__ import annotations

from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import models, schemas


# --------------------------------------------------------------------------- #
# HCP
# --------------------------------------------------------------------------- #
def list_hcps(db: Session) -> list[models.HCP]:
    return list(db.scalars(select(models.HCP).order_by(models.HCP.name)))


def get_hcp(db: Session, hcp_id: int) -> models.HCP | None:
    return db.get(models.HCP, hcp_id)


def find_hcp_by_name(db: Session, name: str) -> models.HCP | None:
    """Fuzzy-ish lookup used by the agent when a rep references an HCP by name."""
    like = f"%{name.strip()}%"
    stmt = select(models.HCP).where(
        or_(models.HCP.name.ilike(like), models.HCP.institution.ilike(like))
    )
    return db.scalars(stmt).first()


def create_hcp(db: Session, payload: schemas.HCPCreate) -> models.HCP:
    hcp = models.HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


# --------------------------------------------------------------------------- #
# Interaction
# --------------------------------------------------------------------------- #
def list_interactions(
    db: Session, hcp_id: int | None = None, limit: int = 100
) -> list[models.Interaction]:
    stmt = select(models.Interaction).order_by(models.Interaction.interaction_date.desc())
    if hcp_id is not None:
        stmt = stmt.where(models.Interaction.hcp_id == hcp_id)
    return list(db.scalars(stmt.limit(limit)))


def get_interaction(db: Session, interaction_id: int) -> models.Interaction | None:
    return db.get(models.Interaction, interaction_id)


def create_interaction(db: Session, data: dict) -> models.Interaction:
    interaction = models.Interaction(**data)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def update_interaction(
    db: Session, interaction: models.Interaction, changes: dict
) -> models.Interaction:
    for field, value in changes.items():
        if value is not None:
            setattr(interaction, field, value)
    db.commit()
    db.refresh(interaction)
    return interaction


# --------------------------------------------------------------------------- #
# Follow-up
# --------------------------------------------------------------------------- #
def list_follow_ups(db: Session, hcp_id: int | None = None) -> list[models.FollowUp]:
    stmt = select(models.FollowUp).order_by(models.FollowUp.due_date)
    if hcp_id is not None:
        stmt = stmt.where(models.FollowUp.hcp_id == hcp_id)
    return list(db.scalars(stmt))


def create_follow_up(
    db: Session,
    hcp_id: int,
    task: str,
    due_date: date | None = None,
    interaction_id: int | None = None,
) -> models.FollowUp:
    follow_up = models.FollowUp(
        hcp_id=hcp_id, task=task, due_date=due_date, interaction_id=interaction_id
    )
    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)
    return follow_up


def get_follow_up(db: Session, follow_up_id: int) -> models.FollowUp | None:
    return db.get(models.FollowUp, follow_up_id)


def update_follow_up(
    db: Session, follow_up: models.FollowUp, changes: dict
) -> models.FollowUp:
    """Apply non-None field changes (task, due_date, status) to a follow-up."""
    for key, value in changes.items():
        if value is not None:
            setattr(follow_up, key, value)
    db.commit()
    db.refresh(follow_up)
    return follow_up


# --------------------------------------------------------------------------- #
# AI Assistant (general-purpose chat, stored day-wise)
# --------------------------------------------------------------------------- #
def add_assistant_message(db: Session, role: str, content: str) -> models.AssistantMessage:
    message = models.AssistantMessage(role=role, content=content)
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def list_assistant_messages(
    db: Session, limit: int = 500
) -> list[models.AssistantMessage]:
    """Return assistant messages in chronological order (oldest first)."""
    stmt = select(models.AssistantMessage).order_by(
        models.AssistantMessage.created_at, models.AssistantMessage.id
    )
    return list(db.scalars(stmt.limit(limit)))


def clear_assistant_messages(db: Session) -> None:
    db.query(models.AssistantMessage).delete()
    db.commit()
