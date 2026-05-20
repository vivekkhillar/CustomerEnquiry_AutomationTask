# Project Progress — Customer Enquiry Automation

This document tracks **what is built**, **how to run it**, and **what comes next**.  
Use it as the single source of truth while building step by step.

**Last updated:** Step 3b complete (PostgreSQL + Docker + repository)

---

## 1. Project goal (from interview spec)

Build an AI-powered system that:

1. Reads customer banking emails (balance, card usage, statements, multi-intent)
2. Detects intent and sentiment
3. Validates account/card details
4. Calls core banking APIs (mocked)
5. Generates professional reply emails

**Stack:** Python · FastAPI · PostgreSQL · LLaMA 3 (Ollama) · LangGraph agents

---

## 2. Overall progress

| Step | Topic | Status | Notes |
|------|--------|--------|--------|
| 1 | Base configuration | ✅ Done | `config/`, `requirements.txt`, `.env`, `utils/config_loader.py` |
| 2 | Data models | ✅ Done | `models/schemas.py` — Pydantic pipeline types |
| 3 | Utilities + Gmail | ✅ Done | Preprocess, masking, logging, IMAP reader |
| 3b | PostgreSQL (Docker) | ✅ Done | Docker Compose, seed data, `database/repository.py` |
| 4 | Mock banking APIs | ⏳ **Next** | FastAPI routes → repository |
| 5 | API HTTP client | ⏳ Not started | `apis/client.py` |
| 6 | LLM service | ⏳ Not started | Ollama + rule fallback |
| 7 | Prompts | ⏳ Not started | Intent, sentiment, response |
| 8 | Agents | ⏳ Not started | 7 agents in `agents/` |
| 9 | Orchestrator | ⏳ Not started | LangGraph workflow |
| 10 | Main CLI + samples | ⏳ Not started | `main.py`, `tests/sample_emails.json` |
| 11 | Tests | ⏳ Not started | Pytest for scenarios 1–5 |
| 12 | Docs + full demo | ⏳ Not started | Architecture, end-to-end |

---

## 3. What exists today (file by file)

### 3.1 Configuration

| File | Purpose |
|------|---------|
| `config/settings.yaml` | LLM, APIs, logging, Gmail, **database** (port 5433) |
| `.env` | Secrets — **not committed** |
| `.env.example` | Template including `DATABASE_URL` |
| `utils/config_loader.py` | Loads YAML + env; builds `database.url` |

**Environment variables:**

```env
# Gmail
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
GMAIL_ENABLED=true

# PostgreSQL (must match docker-compose.yml)
DATABASE_URL=postgresql://banking_user:banking_pass@127.0.0.1:5433/banking_db
```

---

### 3.2 Data models (`models/`)

| Model | Used for |
|-------|----------|
| `IntentType` | `balance_enquiry`, `card_usage`, `statement_request`, `unknown` |
| `SentimentType` | `neutral`, `positive`, `negative`, `urgent` |
| `EmailInput` | Incoming email |
| `ExtractedRequest` | One intent + entities (multi-intent = list) |
| `EmailUnderstanding` | Summary + cleaned text |
| `SentimentResult` | Sentiment + escalation |
| `ValidationResult` | Account/card validation |
| `APICallplan` | API plan + payload |
| `APIExecutionResult` | API result |
| `ProcessingResult` | Final pipeline output |

---

### 3.3 Utilities (`utils/`)

| File | Purpose |
|------|---------|
| `email_processor.py` | Clean/preprocess email text |
| `masking.py` | Mask account/card in responses |
| `logging_config.py` | `logs/app.log` + `logs/audit.log` |
| `gmail_reader.py` | IMAP fetch + `diagnose_inbox()` |
| `config_loader.py` | Central settings |

---

### 3.4 Database (`database/`) — Step 3b ✅

| File | Purpose |
|------|---------|
| `connection.py` | SQLAlchemy engine + session factory |
| `models.py` | ORM: Customer, Account, Card, CardTransaction, Statement |
| `repository.py` | All core banking queries |
| `seed_data.sql` | CREATE tables + seed data (Docker init) |
| `schema.sql` | Reference note only |

**Repository functions:**

| Function | API / scenario |
|----------|----------------|
| `validate_account()` | Validate Account API — Scenarios 1, 5 |
| `validate_card()` | Validate Card API — Scenarios 2, 5 |
| `get_account_balance()` | Balance enquiry — Scenario 1 |
| `get_card_transactions()` | Card usage — Scenario 2 |
| `get_statement()` | Statement — Scenario 3 |
| `get_customer_report()` | Full customer profile (join all tables) |
| `get_customer_by_email()` | Optional lookup by email |

**Seed data (test accounts):**

| Type | Valid values | Invalid (for tests) |
|------|----------------|----------------------|
| Account | `1234567890`, `9876543210` | any other |
| Card | `4567XXXX8901`, `4567890123456789`, `987654321` | `999999999` |
| Statement | `1234567890` + `April 2026` | other periods |

---

### 3.5 Docker (`docker-compose.yml`)

| Setting | Value |
|---------|--------|
| Container | `banking_postgres` |
| Host port | **5433** (avoids conflict with local Postgres on 5432) |
| User / password / DB | `banking_user` / `banking_pass` / `banking_db` |
| Init script | `database/seed_data.sql` mounted on first start |

---

### 3.6 Test scripts (project root)

| Script | What it tests |
|--------|----------------|
| `check_email_read.py` | Preprocess, masking, logging, optional Gmail |
| `check_unread_emails.py` | Gmail IMAP + UNSEEN/ALL diagnosis |
| `check_database.py` | PostgreSQL connection + all repository functions |

---

### 3.7 Not built yet

```
agents/       ← Step 8
apis/         ← Step 4 (next)
prompts/      ← Step 7
workflows/    ← Step 9
tests/        ← Step 10–11
docs/         ← Step 12
main.py       ← Step 10 (placeholder)
```

---

## 4. Current folder structure (actual)

```
CustomerEnquiry_AutomationTask/
├── config/
│   └── settings.yaml
├── database/
│   ├── __init__.py
│   ├── connection.py
│   ├── models.py
│   ├── repository.py
│   ├── seed_data.sql
│   └── schema.sql
├── models/
│   ├── __init__.py
│   └── schemas.py
├── utils/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── email_processor.py
│   ├── masking.py
│   ├── logging_config.py
│   └── gmail_reader.py
├── logs/
├── check_database.py
├── check_email_read.py
├── check_unread_emails.py
├── docker-compose.yml
├── main.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
├── README.md
├── PROGRESS.md
└── CustomerEnquiry_AutomationTask.docx
```

---

## 5. How to run

### 5.1 One-time setup

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — Gmail + DATABASE_URL
```

### 5.2 Start PostgreSQL

```powershell
docker compose up -d postgres
docker compose ps
```

### 5.3 Test database (Step 3b)

```powershell
python check_database.py
```

**Expected:** `Connection test: OK` → `Step 3b repository OK`

### 5.4 Test Gmail (Step 3)

```powershell
python check_unread_emails.py
```

### 5.5 Troubleshooting database

| Symptom | Fix |
|---------|-----|
| `password authentication failed` on port **5432** | Another Postgres on your PC — use port **5433** in `.env` |
| `Connection refused` on 5433 | `docker compose up -d postgres` |
| Empty tables | First init only: `docker compose down -v` then `up` (re-seeds) |
| Wrong Postgres instance | Use `127.0.0.1:5433`, not `localhost:5432` |

---

## 6. Configuration reference

```yaml
# config/settings.yaml
llm:       # Step 6+
apis:      # Step 4 — http://127.0.0.1:8000
logging:
email:     # masking digits
gmail:     # IMAP settings
database:  # host 127.0.0.1, port 5433
```

---

## 7. Business scenarios — progress

| Scenario | Topic | Data layer | Still needed |
|----------|--------|------------|--------------|
| 1 | Balance | ✅ `get_account_balance` | Step 4 API, agents, response |
| 2 | Card txs | ✅ `get_card_transactions` | Step 4 API, agents, response |
| 3 | Statement | ✅ `get_statement` | Step 4 API, agents, response |
| 4 | Multi-intent | ✅ models | Agents + orchestrator |
| 5 | Partial failure | ✅ validate_* | Step 4 API, agents, response |

---

## 8. Architecture (current)

```text
Gmail (IMAP)              ✅ Step 3
    ↓
preprocess_email          ✅ Step 3
    ↓
Agents + LLM              ⏳ Steps 6–9
    ↓
FastAPI mock APIs         ⏳ Step 4 (next)
    ↓
database/repository.py    ✅ Step 3b
    ↓
PostgreSQL (Docker :5433) ✅ Step 3b
    ↓
Response + masking        ⏳ Step 8 (masking ✅)
```

---

## 9. Dependencies (`requirements.txt`)

| Package | Step |
|---------|------|
| fastapi, uvicorn | 4 |
| httpx | 5 |
| pydantic, python-dotenv, pyyaml | 1–2 |
| sqlalchemy, psycopg2-binary | 3b ✅ |
| langchain, langgraph, ollama | 6–9 |
| pytest | 11 |

---

## 10. Security notes

- Never commit `.env`
- Gmail: use App Password only
- Mask account/card in customer responses
- DB credentials in `.env` / `settings.yaml` — dev only

---

## 11. Next step — Step 4 (Mock banking APIs)

**Goal:** Expose `repository.py` functions as REST APIs (interview spec §4.6).

**Create:**

```
apis/
├── __init__.py
├── dependencies.py    # DB session per request
└── mock_banking.py    # FastAPI app
```

**Endpoints:**

| Method | Path | Repository function |
|--------|------|---------------------|
| POST | `/api/v1/validate/account` | `validate_account` |
| POST | `/api/v1/validate/card` | `validate_card` |
| POST | `/api/v1/account/balance` | `get_account_balance` |
| POST | `/api/v1/card/transactions` | `get_card_transactions` |
| POST | `/api/v1/account/statement` | `get_statement` |
| GET | `/health` | health check |

**Run (after Step 4 built):**

```powershell
docker compose up -d postgres
uvicorn apis.mock_banking:app --reload --port 8000
# Open http://127.0.0.1:8000/docs
```

Reply **“start step 4”** or **“implement step 4”** when ready.

---

## 12. Quick command reference

```powershell
.\venv\Scripts\Activate.ps1

# Database
docker compose up -d postgres
python check_database.py

# Gmail
python check_unread_emails.py

# Step 4 (coming next)
# uvicorn apis.mock_banking:app --reload --port 8000
```
