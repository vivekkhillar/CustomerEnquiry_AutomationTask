# Interview Guide — One-Page Pitch

Use this as your **opening narrative** (2–3 minutes), then drill into linked docs as the interviewer asks.

**Last updated:** Steps 1–7 complete (data plane + LLM + prompts verified).

---

## Elevator pitch

> “I built an **AI-powered banking email automation system** that reads customer emails, understands intent and sentiment using **LLaMA 3** (LangChain + Ollama), will orchestrate specialist **agents with LangGraph**, validates account/card data against **PostgreSQL**, calls **mock core banking APIs**, and generates professional replies — including **multi-intent** and **partial failure** handling.”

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
| **PostgreSQL + Docker** | Customer master data | Realistic persistence vs hardcoded dicts |
| **SQLAlchemy** | Data access layer | Repository pattern, testable |
| **LLaMA 3 (Ollama)** | LLM | Local, no cloud keys; runs in Docker on Windows |
| **LangChain** | LLM integration | Prompts, `ChatOllama`, structured outputs |
| **LangGraph** | **Agent orchestration** | Stateful graph, explicit agent pipeline (Step 9) |
| **httpx** | API client | Async calls from agents to FastAPI |
| **Pydantic** | Contracts | Type-safe pipeline state |
| **Gmail IMAP** | Email input | Real inbox integration (optional) |

---

## What is implemented today (Steps 1–7)

| Capability | Status |
|------------|--------|
| Configuration & logging | ✅ |
| Pydantic models | ✅ |
| Email preprocess, masking | ✅ |
| Gmail IMAP reader | ✅ |
| PostgreSQL + seed data (Docker :5433) | ✅ |
| Mock banking APIs + HTTP client | ✅ |
| **LLM service** (`workflows/llm_service.py`) | ✅ — `check_llm.py` |
| **Prompt templates** (`prompts/*.txt`) | ✅ |
| **Ollama via Docker** | ✅ — `banking_ollama` on :11434 |
| Response builder (Scenario 5 template) | ✅ — `check_response_sample.py` |
| LangGraph agents + orchestrator | ⏳ Steps 8–9 (designed — [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)) |
| End-to-end `main.py` pipeline | ⏳ Step 10 |

---

## Five business scenarios (demo talking points)

| # | Scenario | What to show today |
|---|----------|-------------------|
| 1 | Balance enquiry | `check_api.py` / Swagger → validate + balance INR 1,25,000 |
| 2 | Card transactions | Card `4567XXXX8901` → last N transactions |
| 3 | Statement | April 2026 → statement reference + URL |
| 4 | Multi-intent | `check_llm.py` multi-intent JSON + `check_client.py` dual APIs |
| 5 | Partial failure | `check_response_sample.py` — valid balance + invalid card `999999999` |

---

## LangGraph in one sentence

> “Each agent is a **node** in a directed graph; **shared state** carries the email, extracted intents, validation results, and API outputs until the response agent produces the final email.”

Details: [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)

---

## Documents to open during interview

1. Architecture diagram → [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md)
2. API Swagger → `http://127.0.0.1:8000/docs` (after `uvicorn`)
3. LLM demo → `python check_llm.py`
4. Agent graph → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)
5. Live demo script → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)
6. Ollama Docker (if asked) → [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md)

---

## Honest scope statement

- Core banking is **mocked** (FastAPI + Postgres), not a real core system.
- Email **send** (SMTP) is optional; **read** (IMAP) is implemented.
- LLM uses **Ollama** (Docker or native) with **rule-based fallback** when offline.
- **LangGraph pipeline** is fully designed; implementation is the next build phase.

Full list: [05_ASSUMPTIONS_AND_LIMITATIONS.md](05_ASSUMPTIONS_AND_LIMITATIONS.md)
