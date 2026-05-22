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

## Prerequisites

| Requirement | Purpose |
|-------------|---------|
| **Python 3.11+** | Run the application |
| **Docker Desktop** | PostgreSQL + optional Ollama containers |
| **Git** | Clone the repository |
| **Gmail App Password** (optional) | Only if using `--gmail --send` |

---

## How to run the project

### Step 1 — Clone and open the project

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
```

### Step 2 — Create virtual environment and install dependencies

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3 — Configure environment

```powershell
copy .env.example .env
```

Edit `.env` with at least:

```env
DATABASE_URL=postgresql://banking_user:banking_pass@127.0.0.1:5433/banking_db
OLLAMA_BASE_URL=http://localhost:11434
BANKING_API_BASE_URL=http://127.0.0.1:8000
```

For Gmail (optional):

```env
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
GMAIL_ENABLED=true
```

In `config/settings.yaml`, set `gmail.allowed_senders` to your test sender emails, or use `[]` to allow all senders.

### Step 4 — Start infrastructure (Docker)

```powershell
docker compose up -d postgres
```

Optional — LLM (Ollama). The project still runs with **rule-based fallback** if Ollama is off:

```powershell
docker compose up -d ollama
docker exec banking_ollama ollama pull llama3
```

Check containers:

```powershell
docker compose ps
```

**If Postgres was created before latest seed data**, apply patches once:

```powershell
Get-Content scripts\patch_card_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db
Get-Content scripts\patch_statements_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db
```

For a **fresh** database with full seed:

```powershell
docker compose down -v
docker compose up -d postgres
```

### Step 5 — Verify layers (recommended before demo)

Run from project root with venv activated:

| Order | Command | What it checks |
|-------|---------|----------------|
| 1 | `python check_database.py` | PostgreSQL + seed customers/accounts/cards |
| 2 | `python check_api.py` | Mock banking APIs (in-process) |
| 3 | `python check_client.py` | HTTP client to APIs |
| 4 | `python check_llm.py` | Ollama or rule-based NLP |
| 5 | `python check_scenarios.py` | **All 5 business scenarios end-to-end** (fast) |

### Step 6 — Run the full pipeline (main entry point)

**Default mode** — APIs run **inside** Python (no separate uvicorn needed); still uses PostgreSQL.

```powershell
# All 5 sample emails from tests/sample_emails.json
python main.py

# One scenario only
python main.py --scenario scenario_1_balance
python main.py --scenario scenario_2_card
python main.py --scenario scenario_3_statement
python main.py --scenario scenario_4_multi_intent
python main.py --scenario scenario_5_partial_failure

# Custom email text
python main.py --text "Please provide balance for account 1234567890" --subject "Balance request"
```

**Gmail mode** — read unread emails, process, optionally reply:

```powershell
# Process unread only (print reply, do not send)
python main.py --gmail

# Process and SMTP reply to sender
python main.py --gmail --send

# Reply and mark email as read
python main.py --gmail --send --mark-read
```

Thin wrapper (same as `--gmail`):

```powershell
python process_gmail.py
```

### Step 7 — Optional: run mock APIs as HTTP server (Swagger)

Use this to demonstrate **REST → database** in the browser.

**Terminal 1** — keep Postgres running:

```powershell
docker compose up -d postgres
```

**Terminal 2** — API server:

```powershell
uvicorn apis.mock_banking:app --reload --port 8000
```

Open: http://127.0.0.1:8000/docs

**Terminal 3** — pipeline using live HTTP APIs:

```powershell
python main.py --scenario scenario_1_balance --live
python check_api.py --live
python check_client.py --live
```

### Step 8 — What you should see

After `python main.py --scenario scenario_1_balance`:

- Detected intents (e.g. `balance_enquiry`)
- API calls succeeded
- Response email with **Dear Customer**, masked account **XXXX7890**, balance **INR 1,25,000**, customer name from DB
- Audit lines in console; full JSON in `logs/audit.log`

### Execution flow (summary)

```text
main.py
  → AgentOrchestrator (LangGraph: 7 agents)
  → LLM (intent + sentiment) — Ollama or rules
  → Mock banking APIs → database/repository.py → PostgreSQL
  → Response email (template + DB data)
  → optional Gmail SMTP reply
```

Details: [docs/PROJECT_COMPLETE_GUIDE.md](docs/PROJECT_COMPLETE_GUIDE.md)

---

## Quick reference — all `main.py` options

| Command | Description |
|---------|-------------|
| `python main.py` | Run all samples in `tests/sample_emails.json` |
| `python main.py --scenario <key>` | Run one sample scenario |
| `python main.py --text "..."` | Run custom body (`--subject` optional) |
| `python main.py --gmail` | Process unread Gmail (filter: `allowed_senders`) |
| `python main.py --gmail --send` | Process + email reply to sender |
| `python main.py --gmail --send --mark-read` | Reply + mark as read |
| `python main.py --live` | Use uvicorn on port 8000 instead of in-process API |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `connection refused` to Postgres | `docker compose up -d postgres`; use port **5433** in `DATABASE_URL` |
| Only 1 card transaction in reply | Run `scripts/patch_card_seed.sql` (see Step 4) |
| Gmail: no emails found | Mark test mail **unread**; add sender to `allowed_senders` or set `[]` |
| Ollama slow / timeout | Use `check_scenarios.py` (rules work without Ollama); or smaller model |
| `check_orchestrator.py` very slow | Normal with Ollama; prefer `check_scenarios.py` for quick test |
| Invalid account shows wrong masked digits | Pull latest code (`entity_extraction.py` fixes) |

---

## Seed test data (for manual testing)

| Type | Valid examples | Invalid (for error demos) |
|------|----------------|---------------------------|
| Account | `1234567890`, `9876543210` | `12345`, unknown numbers |
| Card | `4567XXXX8901`, `987654321` | `999999999` |
| Statement | `April 2026` for accounts above | other periods |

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
| **[docs/CustomerEnquiry_Execution_Flow_Interview.docx](docs/CustomerEnquiry_Execution_Flow_Interview.docx)** | **Word doc — high-level execution flow (submit in interview)** |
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
