# Customer Enquiry Automation System

Intelligent email processing and automated customer response for banking enquiries (balance, card usage, statements, multi-intent emails).

**Interview stack:** Python · FastAPI · PostgreSQL · LLaMA 3 (Ollama) · LangGraph (agentic AI)

---

## Current status (May 2026)

| Phase | Status |
|-------|--------|
| Steps 1–7 — Config, DB, APIs, LLM, prompts | ✅ Complete |
| Steps 8–9 — 7 agents + LangGraph orchestrator | ✅ Complete |
| Step 10 — `main.py`, Gmail IMAP/SMTP, sample emails | ✅ Complete |
| Production hardening — entity extraction, template replies, multi-intent | ✅ Complete |
| `check_scenarios.py` — fast scenario verification | ✅ Complete |
| Step 11 — formal pytest | ⏳ Optional |
| Interview docs (`docs/`) | ✅ Updated |

**Full build log:** [PROGRESS.md](PROGRESS.md)

---

## What works today

- **End-to-end pipeline:** Gmail or sample email → 7 LangGraph agents → mock APIs → professional reply
- **Multi-intent** (e.g. balance + card in one email) — LLM + rule-based supplement
- **Partial failure** (valid account + invalid card) — Scenario 5
- **DB-driven responses** — balance, transactions, statement reference/URL, customer names
- **Entity safety** — numbers only from email text; LLM `int` JSON coerced; invalid accounts get clear errors
- **Ollama** (Docker or native) with **rule-based fallback** when offline
- **Gmail:** `python main.py --gmail --send`

---

## Quick start

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — Gmail, DATABASE_URL

docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3

# Fast verification (no Ollama required)
python check_scenarios.py

# Full sample run
python main.py
python main.py --scenario scenario_4_multi_intent

# Gmail
python main.py --gmail
python main.py --gmail --send
python main.py --gmail --send --mark-read

# Optional: live API server
uvicorn apis.mock_banking:app --reload --port 8000
```

**Existing Postgres volume?** Apply seed patches if card/statement data is old:

```powershell
Get-Content scripts\patch_card_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db
Get-Content scripts\patch_statements_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db
```

---

## Project structure

```
├── agents/              # 7 LangGraph agent nodes
├── apis/                # Mock FastAPI + client + in-process factory
├── config/              # settings.yaml
├── database/            # PostgreSQL repository + seed_data.sql
├── docs/                # Interview documentation pack
├── models/              # Pydantic schemas
├── prompts/             # LLM prompt templates
├── scripts/             # Ollama setup + DB patch SQL
├── utils/               # Gmail, entity_extraction, response_builder, masking
├── workflows/           # llm_service.py + orchestrator.py
├── tests/               # sample_emails.json
├── check_*.py           # Verification scripts
├── main.py              # Primary CLI entry
├── process_gmail.py     # Wrapper for --gmail
├── docker-compose.yml   # postgres + ollama
├── PROGRESS.md          # Detailed progress & changelog
└── requirements.txt
```

---

## Business scenarios

| # | Sample key | Topic |
|---|------------|--------|
| 1 | `scenario_1_balance` | Account balance |
| 2 | `scenario_2_card` | Last 5 card transactions |
| 3 | `scenario_3_statement` | Bank statement (incl. "below account") |
| 4 | `scenario_4_multi_intent` | Balance + card in one email |
| 5 | `scenario_5_partial_failure` | Valid balance + invalid card |

---

## Documentation

| Document | Topic |
|----------|--------|
| **[docs/INTERVIEW_EXPECTED_DELIVERABLES.md](docs/INTERVIEW_EXPECTED_DELIVERABLES.md)** | **Section 9 spec — what to say in the interview** |
| **[docs/PROJECT_COMPLETE_GUIDE.md](docs/PROJECT_COMPLETE_GUIDE.md)** | Full project explained — flows, functions, connections |
| **[docs/README.md](docs/README.md)** | Index |
| **[docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md)** | Short interview pitch |
| [docs/07_DEMONSTRATION_GUIDE.md](docs/07_DEMONSTRATION_GUIDE.md) | Live demo |
| [docs/04_AGENT_WORKFLOW_LANGGRAPH.md](docs/04_AGENT_WORKFLOW_LANGGRAPH.md) | Agent workflow |
| [docs/OLLAMA_DOCKER.md](docs/OLLAMA_DOCKER.md) | Ollama in Docker |
| [PROGRESS.md](PROGRESS.md) | Build log & recent changes |

---

## License / use

Internal assessment project. Mock banking data only. Do not commit `.env` or real credentials.
