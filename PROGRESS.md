# Project Progress — Customer Enquiry Automation

This document tracks **what is built**, **how to run it**, and **what comes next**.  
Use it as the single source of truth while building step by step.

**Last updated:** May 2026 — Steps 8–9 complete (LangGraph agents + orchestrator)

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
| 4 | Mock banking APIs | ✅ Done | `apis/mock_banking.py` → repository |
| 5 | API HTTP client | ✅ Done | `apis/client.py` — async httpx wrapper |
| 6 | LLM service (LangChain) | ✅ Done | `workflows/llm_service.py` — Ollama + rule fallback |
| 7 | Prompts | ✅ Done | `prompts/*.txt` — intent, sentiment, response, summary |
| — | Response templates | ✅ Done | `utils/response_builder.py`, `check_response_sample.py` |
| — | Ollama in Docker | ✅ Done | `docker-compose.yml` + `docs/OLLAMA_DOCKER.md` |
| 8 | Agents | ✅ Done | 7 agents in `agents/` |
| 9 | Orchestrator | ✅ Done | **LangGraph** `workflows/orchestrator.py` |
| 10 | Main CLI + samples | ✅ Done | `main.py`, `tests/sample_emails.json` |
| 11 | Tests | ⏳ Not started | Pytest for scenarios 1–5 |
| 12 | Interview docs | ✅ Done | `docs/` pack + demo guide |

---

## 3. What exists today (file by file)

### 3.1 Configuration

| File | Purpose |
|------|---------|
| `config/settings.yaml` | LLM, APIs, logging, Gmail, **database** (port 5433) |
| `.env` | Secrets — **not committed** |
| `.env.example` | Template including `DATABASE_URL`, `OLLAMA_BASE_URL` |
| `utils/config_loader.py` | Loads YAML + env; builds `database.url` |

**Environment variables:**

```env
# Gmail
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
GMAIL_ENABLED=true

# PostgreSQL (must match docker-compose.yml)
DATABASE_URL=postgresql://banking_user:banking_pass@127.0.0.1:5433/banking_db

# LLM (Ollama — native or Docker on port 11434)
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3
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
| `response_builder.py` | Spec-style reply email (Scenario 5 partial failure) |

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

| Service | Container | Host port | Purpose |
|---------|-----------|-----------|---------|
| `postgres` | `banking_postgres` | **5433** | Customer master data |
| `ollama` | `banking_ollama` | **11434** | LLaMA 3 runtime (no native install) |

**First-time Ollama model pull:**

```powershell
docker compose up -d ollama
docker exec banking_ollama ollama pull llama3
```

See [docs/OLLAMA_DOCKER.md](docs/OLLAMA_DOCKER.md) or `scripts/setup_ollama_docker.ps1`.

---

### 3.6 Test scripts (project root)

| Script | What it tests |
|--------|----------------|
| `check_email_read.py` | Preprocess, masking, logging, optional Gmail |
| `check_unread_emails.py` | Gmail IMAP + UNSEEN/ALL diagnosis |
| `check_database.py` | PostgreSQL connection + all repository functions |
| `check_api.py` | Mock banking FastAPI (TestClient fallback) |
| `check_client.py` | `BankingAPIClient` → APIs |
| `check_llm.py` | LLM service — Ollama or rule fallback ✅ |
| `check_response_sample.py` | Scenario 5 style response via APIs + `response_builder` |

---

### 3.7 Mock banking APIs (`apis/`) — Step 4 ✅

| File | Purpose |
|------|---------|
| `dependencies.py` | Injects SQLAlchemy `Session` per request |
| `mock_banking.py` | FastAPI app — all core banking endpoints |
| `client.py` | Async HTTP client for agents |

| Method | Path | Repository |
|--------|------|------------|
| GET | `/health` | — |
| POST | `/api/v1/validate/account` | `validate_account` |
| POST | `/api/v1/validate/card` | `validate_card` |
| POST | `/api/v1/account/balance` | `get_account_balance` |
| POST | `/api/v1/card/transactions` | `get_card_transactions` |
| POST | `/api/v1/account/statement` | `get_statement` |
| POST | `/api/v1/customer/report` | `get_customer_report` (bonus) |

---

### 3.8 LLM + prompts — Steps 6–7 ✅

| File | Purpose |
|------|---------|
| `workflows/llm_service.py` | LangChain `ChatOllama` + rule-based fallback |
| `prompts/intent_classification.txt` | Multi-intent + entity JSON |
| `prompts/sentiment_analysis.txt` | Sentiment + escalation |
| `prompts/response_generation.txt` | Customer reply draft |
| `prompts/email_summary.txt` | Short email summary |

| Method | Returns |
|--------|---------|
| `understand_email()` | `EmailUnderstanding` |
| `classify_intents()` | `list[ExtractedRequest]`, summary |
| `analyze_sentiment()` | `SentimentResult` |
| `generate_response()` | response text or None |

**Verified:** `python check_llm.py` — passes with Ollama running or rules-only.

Agents (Step 8) and **LangGraph** (Step 9) will call this service.

---

### 3.9 Agents + LangGraph — Steps 8–9 ✅

| File | Agent / role |
|------|----------------|
| `agents/state.py` | `WorkflowState` (TypedDict + audit reducer) |
| `agents/base.py` | `BaseAgent` |
| `agents/email_understanding.py` | Preprocess + summary |
| `agents/intent_classification.py` | Multi-intent + entities |
| `agents/sentiment.py` | Sentiment + escalation |
| `agents/validation.py` | Validate account/card via API |
| `agents/api_selection.py` | Execute banking APIs |
| `agents/response_generation.py` | LLM or template reply |
| `agents/audit.py` | JSON audit log |
| `workflows/orchestrator.py` | `AgentOrchestrator` + LangGraph compile |
| `apis/factory.py` | In-process or live API client |

**Test:** `python check_orchestrator.py` or `python main.py`

### 3.10 Not built yet

```
tests/test_*.py            ← Step 11 (pytest)
```

---

## 4. Current folder structure (actual)

```
CustomerEnquiry_AutomationTask/
├── config/settings.yaml
├── database/          # connection, models, repository, seed_data.sql
├── models/schemas.py
├── utils/             # config, email, gmail, masking, logging, response_builder
├── workflows/
│   ├── llm_service.py
│   └── __init__.py
├── prompts/           # 4 prompt templates
├── apis/              # mock_banking, client, dependencies
├── docs/              # interview documentation pack
├── scripts/setup_ollama_docker.ps1
├── logs/
├── check_*.py         # verification scripts (see §3.6)
├── docker-compose.yml # postgres + ollama
├── main.py            # placeholder
├── requirements.txt
├── .env / .env.example
├── README.md
└── PROGRESS.md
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
# Edit .env — Gmail, DATABASE_URL, optional OLLAMA_BASE_URL
```

### 5.2 Start infrastructure

```powershell
docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3   # first time only
docker compose ps
```

### 5.3 Run all verification scripts

```powershell
python check_database.py
python check_api.py
python check_client.py
python check_llm.py
python check_response_sample.py
python check_unread_emails.py   # if Gmail enabled
```

---

## 6. Configuration reference

```yaml
# config/settings.yaml
llm:       # Ollama URL, model, fallback_to_rules
apis:      # http://127.0.0.1:8000
logging:
email:     # masking digits
gmail:     # IMAP settings
database:  # host 127.0.0.1, port 5433
```

---

## 7. Business scenarios — progress

| Scenario | Topic | Data + API | LLM (Step 6) | Agents (8–9) |
|----------|--------|------------|--------------|--------------|
| 1 | Balance | ✅ | ✅ classify + rules | ⏳ |
| 2 | Card txs | ✅ | ✅ | ⏳ |
| 3 | Statement | ✅ | ✅ | ⏳ |
| 4 | Multi-intent | ✅ | ✅ multi-intent JSON | ⏳ |
| 5 | Partial failure | ✅ | ✅ + `response_builder` demo | ⏳ |

---

## 8. Architecture (current)

```text
Gmail (IMAP)              ✅ Step 3
    ↓
preprocess_email          ✅ Step 3
    ↓
LLMService (LangChain)    ✅ Steps 6–7  ← check_llm.py
    ↓
Agents + LangGraph        ✅ Steps 8–9
    ↓
BankingAPIClient          ✅ Step 5
    ↓
FastAPI mock APIs         ✅ Step 4
    ↓
database/repository.py    ✅ Step 3b
    ↓
PostgreSQL (Docker :5433) ✅
    ↓
response_builder / LLM    ✅ (template + optional LLM draft)
```

**Ollama:** Docker `banking_ollama` on `:11434` or native install.

---

## 9. Dependencies (`requirements.txt`)

| Package | Step |
|---------|------|
| fastapi, uvicorn | 4 |
| httpx | 5 |
| pydantic, python-dotenv, pyyaml | 1–2 |
| sqlalchemy, psycopg2-binary | 3b |
| langchain, langchain-ollama, langgraph, ollama | 6–9 |
| pytest | 11 |

---

## 10. Security notes

- Never commit `.env`
- Gmail: use App Password only
- Mask account/card in customer responses
- DB credentials in `.env` / `settings.yaml` — dev only

---

## 11. How to run Step 4 (Mock banking APIs)

**Terminal 1 — database:**

```powershell
docker compose up -d postgres
```

**Terminal 2 — API server:**

```powershell
uvicorn apis.mock_banking:app --reload --port 8000
```

- Swagger UI: http://127.0.0.1:8000/docs  
- Health: http://127.0.0.1:8000/health  

**Terminal 3 — test:**

```powershell
python check_api.py
```

---

## 12. How to run Step 5 (API client)

```powershell
docker compose up -d postgres
python check_client.py
```

Optional live HTTP (uvicorn running):

```powershell
uvicorn apis.mock_banking:app --reload --port 8000
python check_client.py --live
```

---

## 13. How to run Step 6–7 (LangChain LLM + prompts)

```powershell
# Option A — Ollama via Docker (recommended on Windows)
docker compose up -d ollama
docker exec banking_ollama ollama pull llama3
python check_llm.py

# Option B — Native Ollama
ollama pull llama3
ollama serve
python check_llm.py
```

See [docs/OLLAMA_DOCKER.md](docs/OLLAMA_DOCKER.md).  
Works **without Ollama** (rule-based fallback for intents/sentiment).

**Scenario 5 response sample (no agents yet):**

```powershell
docker compose up -d postgres
uvicorn apis.mock_banking:app --reload --port 8000
python check_response_sample.py
```

---

## 14. How to run Steps 8–9 (LangGraph end-to-end)

```powershell
docker compose up -d postgres
python check_orchestrator.py

# Or run one scenario / custom text
python main.py --scenario scenario_5_partial_failure
python main.py --text "Please provide balance for account 1234567890"
```

**Note:** With Ollama running, full `check_orchestrator.py` may take several minutes (LLM per node).

## 15. Next step — Step 11 (pytest)

Optional automated tests for scenarios 1–5.

---

## 15. Interview documentation

Full interviewer pack (architecture, LLD, APIs, **LangGraph**, demo):

**[docs/README.md](docs/README.md)** — start with **[docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md)**

---

## 16. Quick command reference

```powershell
.\venv\Scripts\Activate.ps1

# Infrastructure
docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3

# Verification
python check_database.py
python check_api.py
python check_client.py
python check_llm.py
python check_response_sample.py

# APIs (separate terminal)
uvicorn apis.mock_banking:app --reload --port 8000

# Gmail
python check_unread_emails.py
```
