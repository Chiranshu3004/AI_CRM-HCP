# AI-First CRM — HCP Log Interaction Module

A full-stack **AI-first CRM module** that lets pharmaceutical field representatives log
interactions with **Healthcare Professionals (HCPs)** in **two ways**:

1. **Structured Form** — a classic fast-entry form. On save, an LLM auto-generates a
   summary, sentiment, and key topics from the rep's raw notes.
2. **Conversational Chat** — a natural-language assistant powered by a **LangGraph agent**
   that decides which of its **6 tools** to call (log, edit, history, HCP lookup,
   schedule follow-up, next-best-action). Every tool call is traced live in the UI.

> Built to the assignment spec: **React + Redux** frontend, **Python + FastAPI** backend,
> **LangGraph** agent framework (mandatory), **Groq `gemma2-9b-it`** LLM, SQL database,
> and the **Google Inter** typeface.

---

## 1. Architecture

```
┌──────────────────────────────┐         ┌───────────────────────────────────────┐
│  Frontend (React + Redux)     │  HTTP   │  Backend (FastAPI)                     │
│                               │ ──────► │                                        │
│  • Sidebar (HCP list)         │  /api   │  Routers: /hcps /interactions /chat    │
│  • Form mode  ─┐              │         │                                        │
│  • Chat mode  ─┴─ toggle      │         │  ┌──────────────────────────────────┐  │
│  • Interaction list + traces  │ ◄────── │  │ LangGraph Agent                  │  │
│                               │  JSON   │  │  agent_node ⇄ ToolNode(6 tools)  │  │
│  Redux store:                 │         │  │  MemorySaver (per-thread memory) │  │
│   hcps / interactions / chat  │         │  └──────────────┬───────────────────┘  │
└──────────────────────────────┘         │        Groq LLM │ (gemma2-9b-it)        │
                                          │        SQLAlchemy ORM → SQLite/Postgres │
                                          └───────────────────────────────────────┘
```

**Tech stack**

| Layer            | Technology                                             |
|------------------|--------------------------------------------------------|
| Frontend         | React 18, Redux Toolkit, Vite, Axios                   |
| Backend          | Python, FastAPI, SQLAlchemy 2.0, Pydantic v2           |
| AI agent         | **LangGraph** (StateGraph + ToolNode + MemorySaver)    |
| LLM              | **Groq** `gemma2-9b-it` (+ `llama-3.3-70b-versatile`)  |
| Database         | SQLite by default · Postgres/MySQL via `DATABASE_URL`  |
| Font             | Google **Inter**                                       |

---

## 2. The LangGraph Agent

The agent is the heart of the "AI-first" experience. It manages HCP interactions
conversationally by reasoning over the rep's message and calling tools as needed.

**Graph shape:** `START → agent_node → (tools_condition) → ToolNode → agent_node → … → END`,
compiled with a `MemorySaver` checkpointer so each browser thread keeps its conversation
state.

### The 6 tools (2 mandatory + 4 extra)

| # | Tool                       | Mandatory | What it does |
|---|----------------------------|:---------:|--------------|
| 1 | `log_interaction`          | ✅        | Creates an interaction. Uses the **LLM** to summarise notes and extract sentiment, key topics, products, samples, and next steps. |
| 2 | `edit_interaction`         | ✅        | Updates fields on an existing interaction (notes, next steps, status, follow-up date…). |
| 3 | `get_interaction_history`  |           | Returns recent interactions for an HCP. |
| 4 | `get_hcp_details`          |           | Looks up an HCP's profile (specialty, institution, segment). |
| 5 | `schedule_follow_up`       |           | Creates a follow-up task with a due date. |
| 6 | `suggest_next_best_action` |           | Uses the **larger** Groq model to recommend the next best action from interaction history. |

Each tool returns a JSON string; the API surfaces the tool-call trace to the UI via
`ChatResponse.tool_calls`, so you can literally watch the agent work.

---

## 3. Project structure

```
AI-First-CRM-HCP-Module/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py      # LangGraph StateGraph + agent loop
│   │   │   ├── tools.py      # the 6 @tool functions
│   │   │   └── llm.py        # Groq client + note-enrichment helper
│   │   ├── routers/          # hcps, interactions, chat
│   │   ├── config.py         # settings (env-driven, SQLite fallback)
│   │   ├── database.py       # SQLAlchemy engine/session/Base
│   │   ├── models.py         # HCP, Interaction, FollowUp
│   │   ├── schemas.py        # Pydantic request/response models
│   │   ├── crud.py           # DB helpers
│   │   └── main.py           # FastAPI app + CORS + health
│   ├── seed.py               # sample HCPs & interactions
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── api/client.js      # axios API layer
    │   ├── store/            # Redux store + hcps/interactions/chat slices
    │   ├── components/       # Sidebar, LogInteractionForm, ChatInterface, InteractionList
    │   ├── App.jsx
    │   ├── main.jsx
    │   └── index.css         # Inter-based styling
    ├── index.html
    ├── vite.config.js
    └── package.json
```

---

## 4. Getting started

### Prerequisites
- Python 3.10+
- Node.js 18+
- A free **Groq API key** — https://console.groq.com/keys

### 4.1 Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

# configure environment
cp .env.example .env          # (Windows: copy .env.example .env)
# then edit .env and set GROQ_API_KEY=your_key

# seed sample HCPs & interactions
python seed.py

# run the API (http://localhost:8000, docs at /docs)
uvicorn app.main:app --reload
```

> **Database:** with no `DATABASE_URL` set, the app uses a local **SQLite** file
> (`crm.db`) so a reviewer can run it with zero setup. To use Postgres/MySQL, set
> `DATABASE_URL` in `.env`, e.g.
> `postgresql+psycopg2://user:pass@localhost:5432/crm` or
> `mysql+pymysql://user:pass@localhost:3306/crm`.

> **No Groq key?** The app still runs — core logging works and AI enrichment falls back
> gracefully (no summary/sentiment). The chat agent requires a key.

### 4.2 Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Vite proxies `/api` → `http://localhost:8000`, so run the backend first.

---

## 5. Key API endpoints

| Method | Path                          | Purpose                              |
|--------|-------------------------------|--------------------------------------|
| GET    | `/api/health`                 | LLM/model/database status            |
| GET    | `/api/agent/tools`            | Catalogue of the 6 agent tools       |
| GET    | `/api/hcps`                   | List HCPs                            |
| GET    | `/api/hcps/{id}/follow-ups`   | Follow-ups for an HCP                |
| GET/POST | `/api/interactions`         | List / create interactions (AI-enriched on create) |
| PATCH  | `/api/interactions/{id}`      | Edit an interaction                  |
| POST   | `/api/chat`                   | Talk to the LangGraph agent          |

---

## 6. Demo flow (matches the video)

1. Pick an HCP in the sidebar.
2. **Form mode** → write notes → *Log interaction* → watch AI summary + sentiment + tags appear.
3. **Chat mode** → "Log a visit: discussed CardioGuard, very positive, left 2 samples" →
   see `log_interaction` fire in the trace.
4. "Show me the history for this doctor" → `get_interaction_history`.
5. "Schedule a follow-up call next Tuesday" → `schedule_follow_up`.
6. "What's the next best action?" → `suggest_next_best_action`.
7. "Change the last interaction's next step to …" → `edit_interaction`.

---

## 7. Notes on AI usage

Per the assignment, coding and research were assisted by AI tooling. The application
itself is AI-first by design: the LLM performs summarisation/entity-extraction on logging,
and the LangGraph agent orchestrates all conversational actions through its tools.
