# Interview Guide — One-Page Pitch

Use this as your **opening narrative** (2–3 minutes), then drill into linked docs as the interviewer asks.

**Last updated:** May 2026 — **Full pipeline live** (LangGraph + Gmail + multi-intent + DB-driven replies).

---

## Elevator pitch

> “I built an **AI-powered banking email automation system** that reads customer emails (Gmail IMAP or samples), understands intent and sentiment using **LLaMA 3** (LangChain + Ollama), orchestrates **seven specialist agents with LangGraph**, validates account/card data against **PostgreSQL**, calls **mock core banking APIs**, and generates professional replies — including **multi-intent**, **partial failure**, and **anti-hallucination** safeguards so balances and card data always come from the database.”

---

## Problem we solve

Banks receive emails for balance, card usage, and statements. Manual handling is slow and error-prone. Our system automates:

1. Email ingestion (Gmail IMAP / simulated input)
2. NLP/LLM analysis (intent, sentiment, entities)
3. Validation + API orchestration
4. Response generation with masked sensitive data

---

## Technology choices (and why)

| Technology | Role | Why |
|------------|------|-----|
| **Python 3.11+** | Core language | Ecosystem for AI, APIs, data |
| **FastAPI** | Mock core banking | Async, OpenAPI/Swagger, production-style |
| **PostgreSQL + Docker** | Customer master data | Realistic persistence; statements linked to customers via accounts |
| **SQLAlchemy** | Data access layer | Repository pattern, testable |
| **LLaMA 3 (Ollama)** | LLM | Local, no cloud keys; runs in Docker on Windows |
| **LangChain** | LLM integration | Prompts, `ChatOllama`, structured outputs |
| **LangGraph** | **Agent orchestration** | Stateful graph, 7-node pipeline |
| **httpx** | API client | Async calls; in-process ASGI for CLI without uvicorn |
| **Pydantic** | Contracts | Type-safe pipeline state |
| **Gmail IMAP + SMTP** | Email in/out | Real inbox integration |

---

## What is implemented today

| Capability | Status |
|------------|--------|
| Configuration & logging | ✅ |
| Pydantic models | ✅ |
| Email preprocess, masking, **entity extraction** | ✅ |
| Gmail IMAP read + SMTP reply | ✅ |
| PostgreSQL + seed data (Docker :5433) | ✅ |
| Mock banking APIs + HTTP client | ✅ |
| LLM service + rule fallback | ✅ |
| Prompt templates | ✅ |
| Ollama via Docker | ✅ |
| **7 LangGraph agents + orchestrator** | ✅ |
| **Template-first responses** (DB values) | ✅ |
| **Multi-intent** (`_ensure_multi_intents`) | ✅ |
| **Partial failure** (Scenario 5) | ✅ |
| `main.py` + `check_scenarios.py` | ✅ |

---

## Five business scenarios (demo talking points)

| # | Scenario | What to show |
|---|----------|--------------|
| 1 | Balance enquiry | John Doe, INR 1,25,000 from DB — `python main.py --scenario scenario_1_balance` |
| 2 | Card transactions | 5 transactions for `4567XXXX8901` |
| 3 | Statement | April 2026 + “below account” line — customer + download URL |
| 4 | Multi-intent | Balance + card `987654321` (3 txns) — `scenario_4_multi_intent` |
| 5 | Partial failure | Valid balance + invalid card message |

**Fast demo:** `python check_scenarios.py` then `python main.py --scenario scenario_4_multi_intent`

---

## LangGraph in one sentence

> “Each agent is a **node** in a directed graph; **shared state** carries the email, extracted intents, validation results, and API outputs until the response agent produces the final email from **templates + database**, with LLM only when safe.”

Details: [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)

---

## Documents to open during interview

1. Architecture → [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md)
2. API Swagger → `http://127.0.0.1:8000/docs`
3. Scenarios → `python check_scenarios.py`
4. Agent graph → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)
5. Live demo → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)
6. Build log → [../PROGRESS.md](../PROGRESS.md)

---

## Honest scope statement

- Core banking is **mocked** (FastAPI + Postgres), not a real core system.
- Gmail **read and send** are implemented (`main.py --gmail --send`).
- LLM uses **Ollama** with **rule-based fallback** and **template-first** replies for card/statement/multi-intent safety.
- **LangGraph pipeline is fully implemented** — not a future phase.

Full list: [05_ASSUMPTIONS_AND_LIMITATIONS.md](05_ASSUMPTIONS_AND_LIMITATIONS.md)
