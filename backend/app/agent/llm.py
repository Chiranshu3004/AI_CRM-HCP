"""Groq LLM factory + structured-extraction helper used by the Log Interaction tool."""
from __future__ import annotations

import json

from langchain_groq import ChatGroq

from app.config import get_settings

settings = get_settings()


def get_llm(large: bool = False, temperature: float = 0.2) -> ChatGroq:
    """Return a configured ChatGroq client.

    Parameters
    ----------
    large : bool
        Use the larger ``llama-3.3-70b-versatile`` model for richer reasoning
        (e.g. Next Best Action). Defaults to the mandated ``gemma2-9b-it``.
    """
    model = settings.groq_model_large if large else settings.groq_model
    return ChatGroq(
        model=model,
        api_key=settings.groq_api_key,
        temperature=temperature,
    )


_EXTRACTION_SYSTEM = """You are a life-sciences CRM assistant helping a pharmaceutical \
field representative log an interaction with a Healthcare Professional (HCP).

Given the rep's raw notes, produce a STRICT JSON object with these keys:
- "summary": a concise 1-2 sentence professional summary of the interaction.
- "sentiment": one of "positive", "neutral", "negative" (the HCP's overall stance).
- "key_topics": array of short topic strings (e.g. ["dosing", "efficacy data"]).
- "products_discussed": array of product/brand names mentioned (empty if none).
- "samples_dropped": array of sample product names left with the HCP (empty if none).
- "next_steps": a short recommended follow-up action for the rep.

Return ONLY the JSON object. Do not add commentary or markdown fences."""


def extract_interaction_insights(notes: str) -> dict:
    """Use the LLM to summarise notes and extract structured entities.

    Falls back to a safe, empty structure if the LLM call fails so the core
    logging flow never breaks.
    """
    fallback = {
        "summary": (notes or "").strip()[:280],
        "sentiment": "neutral",
        "key_topics": [],
        "products_discussed": [],
        "samples_dropped": [],
        "next_steps": "",
    }
    if not settings.llm_enabled or not notes or not notes.strip():
        return fallback

    try:
        llm = get_llm(temperature=0.1)
        resp = llm.invoke(
            [
                ("system", _EXTRACTION_SYSTEM),
                ("human", f"Rep notes:\n{notes.strip()}"),
            ]
        )
        content = resp.content if isinstance(resp.content, str) else str(resp.content)
        content = content.strip()
        # Be resilient to accidental ```json fences.
        if content.startswith("```"):
            content = content.strip("`")
            content = content.split("\n", 1)[-1] if "\n" in content else content
            content = content.replace("json", "", 1).strip()
        data = json.loads(content)
        # Merge onto fallback to guarantee all keys exist.
        return {**fallback, **{k: data.get(k, fallback[k]) for k in fallback}}
    except Exception:  # noqa: BLE001 — never let enrichment break logging
        return fallback


_ASSISTANT_SYSTEM = """You are a helpful, knowledgeable AI assistant embedded in a \
pharmaceutical field-CRM app. You help a field representative even when no HCP \
(doctor) is selected.

You can answer general questions on any topic, explain medical/scientific \
concepts, help draft emails and messages, summarise, brainstorm talking points, \
and assist with day-to-day tasks. Be accurate, concise, friendly and \
professional. If a question needs specific patient advice or clinical decisions, \
add a brief reminder that a qualified professional should be consulted. Reply in \
plain, readable text (use short lists only when they genuinely help)."""


def run_general_assistant(history: list[dict], message: str) -> str:
    """Answer a free-form user question as a general assistant.

    Parameters
    ----------
    history : list[dict]
        Prior turns as ``{"role": "user"|"assistant", "content": str}`` for context.
    message : str
        The new user message.
    """
    if not settings.llm_enabled:
        return (
            "The AI assistant is not configured. Add a valid GROQ_API_KEY to the "
            "backend .env file to start chatting."
        )

    try:
        llm = get_llm(temperature=0.4)
        msgs: list = [("system", _ASSISTANT_SYSTEM)]
        for turn in history:
            role = "ai" if turn.get("role") == "assistant" else "human"
            msgs.append((role, turn.get("content", "")))
        msgs.append(("human", message))
        resp = llm.invoke(msgs)
        return resp.content if isinstance(resp.content, str) else str(resp.content)
    except Exception:  # noqa: BLE001 — surface a friendly error instead of a 500
        return (
            "⚠️ Sorry, I couldn't reach the AI service just now. Please check the "
            "backend connection and try again."
        )
