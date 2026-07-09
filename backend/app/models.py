"""ORM models for the HCP CRM domain.

Entities
--------
- HCP          : a Healthcare Professional (e.g. a physician the rep calls on)
- Interaction  : a logged touch-point between a field rep and an HCP
- FollowUp     : a scheduled next action tied to an HCP / interaction
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class HCP(Base):
    """A Healthcare Professional that field representatives interact with."""

    __tablename__ = "hcps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    specialty: Mapped[str | None] = mapped_column(String(120))
    institution: Mapped[str | None] = mapped_column(String(200))
    city: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(160))
    phone: Mapped[str | None] = mapped_column(String(60))
    # A/B/C segmentation commonly used in pharma territory management.
    segment: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    interactions: Mapped[list["Interaction"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )
    follow_ups: Mapped[list["FollowUp"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    """A single logged interaction (call/visit/email/virtual) with an HCP."""

    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id"), nullable=False, index=True)

    rep_name: Mapped[str] = mapped_column(String(160), default="Field Rep")
    interaction_type: Mapped[str] = mapped_column(String(40), default="visit")  # visit/call/email/virtual
    interaction_date: Mapped[date] = mapped_column(Date, default=date.today)
    channel: Mapped[str | None] = mapped_column(String(60))  # in-person/phone/video/email

    # Free-text notes captured by the rep or produced from the chat transcript.
    notes: Mapped[str | None] = mapped_column(Text)

    # AI-enriched fields (populated by the LLM via the Log Interaction tool).
    summary: Mapped[str | None] = mapped_column(Text)
    sentiment: Mapped[str | None] = mapped_column(String(20))  # positive/neutral/negative
    key_topics: Mapped[list | None] = mapped_column(JSON)
    products_discussed: Mapped[list | None] = mapped_column(JSON)
    samples_dropped: Mapped[list | None] = mapped_column(JSON)
    next_steps: Mapped[str | None] = mapped_column(Text)

    follow_up_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), default="logged")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    hcp: Mapped["HCP"] = relationship(back_populates="interactions")


class FollowUp(Base):
    """A scheduled follow-up task created for an HCP / interaction."""

    __tablename__ = "follow_ups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id"), nullable=False, index=True)
    interaction_id: Mapped[int | None] = mapped_column(ForeignKey("interactions.id"))

    task: Mapped[str] = mapped_column(Text, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    hcp: Mapped["HCP"] = relationship(back_populates="follow_ups")


class AssistantMessage(Base):
    """A message in the general-purpose AI Assistant chat (stored day-wise).

    Independent of any HCP — lets the rep ask the AI anything even when no
    doctor is available. Messages are timestamped so the UI can group the
    conversation history by day.
    """

    __tablename__ = "assistant_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user / assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
