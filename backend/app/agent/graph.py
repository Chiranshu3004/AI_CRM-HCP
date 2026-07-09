"""LangGraph agent that orchestrates HCP interaction management.

Architecture
------------
A classic ReAct-style loop built explicitly with ``StateGraph``:

    START ─▶ agent ──(tool calls?)──▶ tools ─▶ agent ─▶ ... ─▶ END
                     └──(no calls)───────────────────────────▶ END

* ``agent`` node  : the Groq LLM (gemma2-9b-it) bound to the six CRM tools.
* ``tools`` node  : a prebuilt ToolNode that executes any requested tool calls.
* conditional edge: ``tools_condition`` routes to the tools node while the LLM
  keeps requesting tools, otherwise ends the turn.

A ``MemorySaver`` checkpointer persists conversation state per ``thread_id`` so
the chat interface supports true multi-turn dialogue.
"""
from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.llm import get_llm
from app.agent.tools import ALL_TOOLS
from app.config import get_settings
from app.schemas import ToolCallTrace

settings = get_settings()


SYSTEM_PROMPT = """You are the AI assistant inside an AI-first CRM, helping a \
pharmaceutical field representative manage interactions with Healthcare \
Professionals (HCPs).

You can log new interactions, edit existing ones, look up an HCP's profile and \
history, schedule follow-ups, and recommend the next best action — all via your \
tools. Always:
- Identify the HCP by name or id before acting; if ambiguous, ask a brief \
clarifying question.
- When the rep describes a meeting/call, call `log_interaction` with their raw \
words as `notes` (the tool handles summarisation and entity extraction).
- After a tool runs, confirm what you did in one friendly, concise sentence and \
surface the key result (e.g. the interaction id, summary or recommendation).
- Never invent HCP data — rely on tool results.

Today's date context is available to you. Keep responses short and professional."""


class AgentState(TypedDict):
    """Graph state: a running list of conversation messages."""

    messages: Annotated[list[BaseMessage], add_messages]


def _build_graph():
    """Compile the LangGraph app with a checkpointer, or None if LLM disabled."""
    if not settings.llm_enabled:
        return None

    llm = get_llm(temperature=0.2)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def agent_node(state: AgentState) -> dict:
        """Invoke the tool-bound LLM on the current message history."""
        messages = state["messages"]
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=SYSTEM_PROMPT), *messages]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))

    graph.add_edge(START, "agent")
    # tools_condition -> "tools" if the last AI message requested tools, else END.
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=MemorySaver())


# Compiled once at import time and reused across requests.
AGENT_APP = _build_graph()


def run_agent(message: str, thread_id: str = "default", hcp_id: int | None = None):
    """Run one conversational turn through the agent.

    Returns
    -------
    (reply, tool_calls) : tuple[str, list[ToolCallTrace]]
    """
    if AGENT_APP is None:
        return (
            "The AI agent is not configured. Add a valid GROQ_API_KEY to the "
            "backend .env file to enable the conversational interface.",
            [],
        )

    context = ""
    if hcp_id is not None:
        context = f"(Context: the rep is currently focused on HCP id={hcp_id}.)\n"

    config = {"configurable": {"thread_id": thread_id}}
    result = AGENT_APP.invoke(
        {"messages": [HumanMessage(content=f"{context}{message}")]},
        config=config,
    )

    messages = result["messages"]

    # Collect tool-call traces by pairing AI tool calls with their ToolMessage results.
    traces: list[ToolCallTrace] = []
    tool_results: dict[str, str] = {}
    for msg in messages:
        if msg.__class__.__name__ == "ToolMessage":
            tool_results[getattr(msg, "tool_call_id", "")] = str(msg.content)
    for msg in messages:
        for call in getattr(msg, "tool_calls", []) or []:
            traces.append(
                ToolCallTrace(
                    tool=call.get("name", "unknown"),
                    args=call.get("args", {}),
                    result=tool_results.get(call.get("id", ""), ""),
                )
            )

    # Final assistant text = last AIMessage with no pending tool calls.
    reply = ""
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and not getattr(msg, "tool_calls", None):
            reply = msg.content if isinstance(msg.content, str) else str(msg.content)
            break

    return reply or "Done.", traces
