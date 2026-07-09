"""Pydantic schemas (request/response contracts) for the API."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------------------------------- #
# HCP
# --------------------------------------------------------------------------- #
class HCPBase(BaseModel):
    name: str
    specialty: str | None = None
    institution: str | None = None
    city: str | None = None
    email: str | None = None
    phone: str | None = None
    segment: str | None = None


class HCPCreate(HCPBase):
    pass


class HCPRead(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


# --------------------------------------------------------------------------- #
# Interaction
# --------------------------------------------------------------------------- #
class InteractionBase(BaseModel):
    hcp_id: int
    rep_name: str = "Field Rep"
    interaction_type: str = "visit"
    interaction_date: date = Field(default_factory=date.today)
    channel: str | None = None
    notes: str | None = None
    products_discussed: list[str] | None = None
    samples_dropped: list[str] | None = None
    next_steps: str | None = None
    follow_up_date: date | None = None


class InteractionCreate(InteractionBase):
    """Payload for the structured form. AI enrichment happens server-side."""

    # When true, the backend runs the LLM to summarise/extract entities.
    enrich_with_ai: bool = True


class InteractionUpdate(BaseModel):
    interaction_type: str | None = None
    interaction_date: date | None = None
    channel: str | None = None
    notes: str | None = None
    summary: str | None = None
    sentiment: str | None = None
    key_topics: list[str] | None = None
    products_discussed: list[str] | None = None
    samples_dropped: list[str] | None = None
    next_steps: str | None = None
    follow_up_date: date | None = None
    status: str | None = None


class InteractionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hcp_id: int
    rep_name: str
    interaction_type: str
    interaction_date: date
    channel: str | None
    notes: str | None
    summary: str | None
    sentiment: str | None
    key_topics: list | None
    products_discussed: list | None
    samples_dropped: list | None
    next_steps: str | None
    follow_up_date: date | None
    status: str
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------------------------------- #
# Follow-up
# --------------------------------------------------------------------------- #
class FollowUpRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hcp_id: int
    interaction_id: int | None
    task: str
    due_date: date | None
    status: str
    created_at: datetime


class FollowUpUpdate(BaseModel):
    """Reschedule (new due_date/task) or cancel/complete (status) a follow-up."""

    task: str | None = None
    due_date: date | None = None
    status: str | None = None


# --------------------------------------------------------------------------- #
# Chat (conversational interface backed by the LangGraph agent)
# --------------------------------------------------------------------------- #
class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"
    hcp_id: int | None = None  # optional context: the HCP currently in focus


class ToolCallTrace(BaseModel):
    """A record of a tool the agent invoked — surfaced to the UI for the demo."""

    tool: str
    args: dict
    result: str


class ChatResponse(BaseModel):
    reply: str
    thread_id: str
    tool_calls: list[ToolCallTrace] = []


# --------------------------------------------------------------------------- #
# AI Assistant (general-purpose chat, independent of any HCP)
# --------------------------------------------------------------------------- #
class AssistantRequest(BaseModel):
    message: str


class AssistantMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role: str
    content: str
    created_at: datetime


class AssistantReply(BaseModel):
    reply: str
    user_message: AssistantMessageRead
    assistant_message: AssistantMessageRead
