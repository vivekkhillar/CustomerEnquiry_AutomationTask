# Customer Enquiry Automation System

Intelligent email processing and automated customer response for banking enquiries (balance, card usage, statements, multi-intent emails).

**Interview stack:** Python · FastAPI · PostgreSQL · LLaMA 3 (Ollama) · LangGraph (agentic AI)

---

## Current status

| Phase | Status |
|-------|--------|
| Step 1 — Configuration | ✅ Complete |
| Step 2 — Data models | ✅ Complete |
| Step 3 — Utils + Gmail IMAP | ✅ Complete |
| Step 3b — PostgreSQL (Docker) | ✅ Complete |
| Step 4 — Mock banking APIs | ✅ Complete |
| Step 5 — API HTTP client | ✅ Complete |
| Step 6 — LLM (LangChain + Ollama) | ✅ Complete — `check_llm.py` verified |
| Step 7 — Prompts | ✅ Complete |
| Ollama via Docker | ✅ Available in `docker-compose.yml` |
| Response templates (Scenario 5) | ✅ `utils/response_builder.py` |
| Steps 8–9 — Agents + LangGraph | ✅ Complete |
| Step 10 — CLI + sample emails | ✅ Complete |
| Step 11 — pytest | ⏳ Optional |
| Interview docs (`docs/`) | ✅ Complete |

**Build log and run commands:** [PROGRESS.md](PROGRESS.md)

---

## What works today

- Load settings from `config/settings.yaml` + `.env`
- Pydantic models for email, intents, sentiment, validation, API results
- Email text preprocessing and account/card masking
- Application and audit logging (`logs/`)
- Gmail inbox fetch via **IMAP** (unread or all, optional sender filter)
- PostgreSQL customer data via Docker (`database/repository.py`)
- FastAPI mock banking APIs (`apis/mock_banking.py`)
- Async API client for agents (`apis/client.py`)
- **LangChain LLM service** — LLaMA 3 via Ollama with rule-based fallback (`workflows/llm_service.py`)
- Prompt templates for intent, sentiment, response, summary (`prompts/`)
- Spec-style customer reply builder for partial-failure emails (`utils/response_builder.py`)
- **Ollama in Docker** — no native Windows install required ([docs/OLLAMA_DOCKER.md](docs/OLLAMA_DOCKER.md))
- **LangGraph agent pipeline** — 7 agents, multi-intent, partial failure, audited responses

---

## Quick start

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — Gmail, DATABASE_URL

# Infrastructure
docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3

# Verification
python check_database.py
python check_api.py
python check_client.py
python check_llm.py
python check_orchestrator.py

# Full pipeline demo (all 5 scenarios)
python main.py

# Gmail: unread → process → reply to same sender
python process_gmail.py --dry-run
python process_gmail.py --send

# Mock APIs (second terminal)
uvicorn apis.mock_banking:app --reload --port 8000
python check_response_sample.py
```

---

## Project structure (current)

```
├── apis/              # Mock FastAPI + HTTP client
├── config/            # settings.yaml
├── database/          # PostgreSQL repository + seed
├── docs/              # Interview documentation pack
├── models/            # Pydantic schemas
├── prompts/           # LLM prompt templates
├── scripts/           # setup_ollama_docker.ps1
├── utils/             # Gmail, masking, logging, response_builder
├── agents/            # 7 LangGraph agent nodes
├── workflows/         # llm_service.py + orchestrator.py
├── tests/             # sample_emails.json
├── check_*.py         # Step verification scripts
├── docker-compose.yml # postgres + ollama
├── main.py            # Step 10 entry (placeholder)
├── PROGRESS.md
└── requirements.txt
```

---

## Documentation

### Interview deliverables

| Document | Topic |
|----------|--------|
| **[docs/README.md](docs/README.md)** | Index of all interview docs |
| **[docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md)** | One-page pitch & talking points |
| [docs/01_SOLUTION_ARCHITECTURE.md](docs/01_SOLUTION_ARCHITECTURE.md) | Solution architecture |
| [docs/02_LOW_LEVEL_DESIGN.md](docs/02_LOW_LEVEL_DESIGN.md) | Low-level design |
| [docs/03_API_SPECIFICATION.md](docs/03_API_SPECIFICATION.md) | API specifications |
| [docs/04_AGENT_WORKFLOW_LANGGRAPH.md](docs/04_AGENT_WORKFLOW_LANGGRAPH.md) | **LangGraph** agent workflow (planned Step 9) |
| [docs/05_ASSUMPTIONS_AND_LIMITATIONS.md](docs/05_ASSUMPTIONS_AND_LIMITATIONS.md) | Assumptions & limitations |
| [docs/06_DEVELOPMENT_DELIVERABLES.md](docs/06_DEVELOPMENT_DELIVERABLES.md) | Development deliverables |
| [docs/07_DEMONSTRATION_GUIDE.md](docs/07_DEMONSTRATION_GUIDE.md) | Live demonstration guide |
| [docs/OLLAMA_DOCKER.md](docs/OLLAMA_DOCKER.md) | Run Ollama via Docker |

### Build log

- **[PROGRESS.md](PROGRESS.md)** — Step-by-step status and commands
- **CustomerEnquiry_AutomationTask.docx** — Original interview specification

---

## License / use

Internal assessment project. Uses mock banking data only. Do not commit `.env` or real credentials.
