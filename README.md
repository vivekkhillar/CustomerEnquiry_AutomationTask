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
| Step 4 — Mock banking APIs | ⏳ **Next** |
| Steps 5–12 — Client, LLM, agents, orchestrator | ⏳ Not started |

**For full details of what is built, how to run tests, and what comes next, see [PROGRESS.md](PROGRESS.md).**

---

## What works today

- Load settings from `config/settings.yaml` + `.env`
- Pydantic models for email, intents, sentiment, validation, API results
- Email text preprocessing and account/card masking
- Application and audit logging (`logs/`)
- Gmail inbox fetch via **IMAP** (unread or all, optional sender filter)
- PostgreSQL customer data via Docker (`database/repository.py`)

---

## Quick start

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — set GMAIL_ENABLED=true and App Password
python check_unread_emails.py

# Database (Step 3b)
docker compose up -d postgres
python check_database.py
```

---

## Project structure (target)

```
├── agents/           # Step 8 — agent implementations
├── apis/             # Step 4 — mock banking FastAPI
├── database/         # Step 3b — PostgreSQL access
├── models/           # ✅ Pydantic schemas
├── prompts/          # Step 7 — LLM prompts
├── workflows/        # Step 9 — LangGraph orchestrator
├── utils/            # ✅ config, Gmail, logging, masking
├── config/           # ✅ settings.yaml
├── logs/             # ✅ runtime logs
├── tests/            # Step 11
├── main.py           # Step 10 — CLI entry
├── PROGRESS.md       # ✅ build log & run guide
└── requirements.txt
```

---

## Documentation

- **[PROGRESS.md](PROGRESS.md)** — Step-by-step progress, files explained, troubleshooting, roadmap
- **CustomerEnquiry_AutomationTask.docx** — Original interview specification

---

## License / use

Internal assessment project. Uses mock banking data only. Do not commit `.env` or real credentials.
