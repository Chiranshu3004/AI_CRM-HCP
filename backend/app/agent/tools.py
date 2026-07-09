"""LangGraph agent tools for HCP sales activities.

The assignment requires a minimum of five tools, two of which are mandatory:
``log_interaction`` and ``edit_interaction``. We implement six:

1. log_interaction        (mandatory) — capture + LLM-enrich a new interaction
2. edit_interaction       (mandatory) — modify a previously logged interaction
3. get_interaction_history            — retrieve recent interactions for an HCP
4. get_hcp_details                    — fetch an HCP's profile / territory data
5. schedule_follow_up                 — create a follow-up task / reminder
6. suggest_next_best_action           — LLM-driven sales recommendation

Each tool is DB-backed and returns a compact JSON string so the LLM can reason
over structured results and the UI can render a tool-call trace.
"""
from __future__ import annotations

import json
from datetime import date, datetime

from langchain_core.tools import tool

from app import crud
from app.agent.llm import extract_interaction_insights, get_llm
from app.config import get_settings
from app.database import SessionLocal

settings = get_settings()


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _resolve_hcp(db, hcp_id: int | None, hcp_name: str | None):
    """Resolve an HCP either by id or by (partial) name."""
    if hcp_id:
        return crud.get_hcp(db, hcp_id)
    if hcp_name:
        return crud.find_hcp_by_name(db, hcp_name)
    return None


# --------------------------------------------------------------------------- #
# Tool 1 — Log Interaction (mandatory)
# --------------------------------------------------------------------------- #
@tool
def log_interaction(
    notes: str,
    hcp_name: str | None = None,
    hcp_id: int | None = None,
    interaction_type: str = "visit",
    interaction_date: str | None = None,
    rep_name: str = "Field Rep",
) -> str:
    """Log a new interaction with an HCP.

    Captures the rep's raw ``notes`` and uses the LLM to generate a summary and
    extract structured entities (sentiment, key topics, products discussed,
    samples dropped, recommended next steps) before persisting the record.

    Provide either ``hcp_id`` or ``hcp_name`` to identify the HCP.
    ``interaction_type`` is one of visit/call/email/virtual.
    ``interaction_date`` accepts YYYY-MM-DD (defaults to today).
    """
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_id, hcp_name)
        if not hcp:
            return json.dumps(
                {"status": "error", "message": f"HCP not found: {hcp_name or hcp_id}"}
            )

        insights = extract_interaction_insights(notes)
        record = crud.create_interaction(
            db,
            {
                "hcp_id": hcp.id,
                "rep_name": rep_name,
                "interaction_type": interaction_type,
                "interaction_date": _parse_date(interaction_date) or date.today(),
                "notes": notes,
                "summary": insights["summary"],
                "sentiment": insights["sentiment"],
                "key_topics": insights["key_topics"],
                "products_discussed": insights["products_discussed"],
                "samples_dropped": insights["samples_dropped"],
                "next_steps": insights["next_steps"],
                "status": "logged",
            },
        )
        return json.dumps(
            {
                "status": "success",
                "action": "logged",
                "interaction_id": record.id,
                "hcp": hcp.name,
                "summary": record.summary,
                "sentiment": record.sentiment,
                "key_topics": record.key_topics,
                "products_discussed": record.products_discussed,
                "next_steps": record.next_steps,
            }
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Tool 2 — Edit Interaction (mandatory)
# --------------------------------------------------------------------------- #
@tool
def edit_interaction(
    interaction_id: int,
    notes: str | None = None,
    interaction_type: str | None = None,
    interaction_date: str | None = None,
    next_steps: str | None = None,
    status: str | None = None,
    re_enrich: bool = False,
) -> str:
    """Edit an existing interaction identified by ``interaction_id``.

    Any field left as None is unchanged. If ``re_enrich`` is true and new
    ``notes`` are provided, the LLM re-generates the summary and entities.
    """
    db = SessionLocal()
    try:
        record = crud.get_interaction(db, interaction_id)
        if not record:
            return json.dumps(
                {"status": "error", "message": f"Interaction {interaction_id} not found"}
            )

        changes: dict = {
            "interaction_type": interaction_type,
            "interaction_date": _parse_date(interaction_date),
            "next_steps": next_steps,
            "status": status,
        }
        if notes is not None:
            changes["notes"] = notes
            if re_enrich:
                insights = extract_interaction_insights(notes)
                changes.update(
                    summary=insights["summary"],
                    sentiment=insights["sentiment"],
                    key_topics=insights["key_topics"],
                    products_discussed=insights["products_discussed"],
                    samples_dropped=insights["samples_dropped"],
                )

        crud.update_interaction(db, record, changes)
        return json.dumps(
            {
                "status": "success",
                "action": "edited",
                "interaction_id": record.id,
                "summary": record.summary,
                "next_steps": record.next_steps,
                "current_status": record.status,
            }
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Tool 3 — Get Interaction History
# --------------------------------------------------------------------------- #
@tool
def get_interaction_history(
    hcp_name: str | None = None, hcp_id: int | None = None, limit: int = 5
) -> str:
    """Retrieve the most recent interactions for an HCP (by id or name)."""
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_id, hcp_name)
        if not hcp:
            return json.dumps(
                {"status": "error", "message": f"HCP not found: {hcp_name or hcp_id}"}
            )
        rows = crud.list_interactions(db, hcp_id=hcp.id, limit=limit)
        return json.dumps(
            {
                "status": "success",
                "hcp": hcp.name,
                "count": len(rows),
                "interactions": [
                    {
                        "id": r.id,
                        "date": r.interaction_date.isoformat(),
                        "type": r.interaction_type,
                        "summary": r.summary,
                        "sentiment": r.sentiment,
                        "next_steps": r.next_steps,
                    }
                    for r in rows
                ],
            }
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Tool 4 — Get HCP Details
# --------------------------------------------------------------------------- #
@tool
def get_hcp_details(hcp_name: str | None = None, hcp_id: int | None = None) -> str:
    """Fetch an HCP's profile: specialty, institution, city and segment."""
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_id, hcp_name)
        if not hcp:
            return json.dumps(
                {"status": "error", "message": f"HCP not found: {hcp_name or hcp_id}"}
            )
        return json.dumps(
            {
                "status": "success",
                "id": hcp.id,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "institution": hcp.institution,
                "city": hcp.city,
                "segment": hcp.segment,
                "email": hcp.email,
                "phone": hcp.phone,
            }
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Tool 5 — Schedule Follow-up
# --------------------------------------------------------------------------- #
@tool
def schedule_follow_up(
    task: str,
    hcp_name: str | None = None,
    hcp_id: int | None = None,
    due_date: str | None = None,
    interaction_id: int | None = None,
) -> str:
    """Create a follow-up task/reminder for an HCP.

    ``due_date`` accepts YYYY-MM-DD. Optionally link it to an ``interaction_id``.
    """
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_id, hcp_name)
        if not hcp:
            return json.dumps(
                {"status": "error", "message": f"HCP not found: {hcp_name or hcp_id}"}
            )
        fu = crud.create_follow_up(
            db,
            hcp_id=hcp.id,
            task=task,
            due_date=_parse_date(due_date),
            interaction_id=interaction_id,
        )
        return json.dumps(
            {
                "status": "success",
                "action": "follow_up_scheduled",
                "follow_up_id": fu.id,
                "hcp": hcp.name,
                "task": fu.task,
                "due_date": fu.due_date.isoformat() if fu.due_date else None,
            }
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Tool 6 — Suggest Next Best Action (LLM-driven)
# --------------------------------------------------------------------------- #
@tool
def suggest_next_best_action(hcp_name: str | None = None, hcp_id: int | None = None) -> str:
    """Recommend the next best sales action for an HCP.

    Reasons over the HCP's profile and recent interaction history using the
    larger Groq model to propose a concrete, prioritised next step.
    """
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_id, hcp_name)
        if not hcp:
            return json.dumps(
                {"status": "error", "message": f"HCP not found: {hcp_name or hcp_id}"}
            )
        rows = crud.list_interactions(db, hcp_id=hcp.id, limit=5)
        history = [
            {
                "date": r.interaction_date.isoformat(),
                "summary": r.summary,
                "sentiment": r.sentiment,
                "next_steps": r.next_steps,
            }
            for r in rows
        ]

        if not settings.llm_enabled:
            return json.dumps(
                {
                    "status": "success",
                    "hcp": hcp.name,
                    "recommendation": "Schedule a follow-up visit to review recent "
                    "discussion points and address open questions.",
                    "note": "LLM disabled — heuristic recommendation.",
                }
            )

        llm = get_llm(large=True, temperature=0.3)
        prompt = (
            "You are a pharmaceutical sales strategist. Based on the HCP profile "
            "and recent interactions, recommend the single next best action for the "
            "field rep. Be specific and concise (2-3 sentences).\n\n"
            f"HCP: {hcp.name} | Specialty: {hcp.specialty} | Segment: {hcp.segment}\n"
            f"Recent interactions: {json.dumps(history)}"
        )
        resp = llm.invoke(prompt)
        recommendation = resp.content if isinstance(resp.content, str) else str(resp.content)
        return json.dumps(
            {"status": "success", "hcp": hcp.name, "recommendation": recommendation.strip()}
        )
    finally:
        db.close()


# Ordered list consumed by the graph and exposed to the UI ("5 tools" demo).
ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    get_interaction_history,
    get_hcp_details,
    schedule_follow_up,
    suggest_next_best_action,
]
