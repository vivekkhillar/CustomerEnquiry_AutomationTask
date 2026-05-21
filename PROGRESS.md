# Project Progress — Customer Enquiry Automation

This document tracks **what is built**, **how to run it**, and **what comes next**.  
Use it as the single source of truth while building step by step.

**Last updated:** May 2026 — **End-to-end pipeline complete** (LangGraph + Gmail + production hardening)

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
| 3 | Utilities + Gmail | ✅ Done | Preprocess, masking, logging, IMAP reader, SMTP reply |
| 3b | PostgreSQL (Docker) | ✅ Done | Docker Compose, seed data, `database/repository.py` |
| 4 | Mock banking APIs | ✅ Done | `apis/mock_banking.py` → repository |
| 5 | API HTTP client | ✅ Done | `apis/client.py`, `apis/factory.py` (in-process ASGI) |
| 6 | LLM service (LangChain) | ✅ Done | `workflows/llm_service.py` — Ollama + rule fallback |
| 7 | Prompts | ✅ Done | `prompts/*.txt` — intent, sentiment, response, summary |
| — | Response templates | ✅ Done | `utils/response_builder.py` — DB-driven replies |
| — | Entity extraction | ✅ Done | `utils/entity_extraction.py` — anti-hallucination |
| — | Ollama in Docker | ✅ Done | `docker-compose.yml` + `docs/OLLAMA_DOCKER.md` |
| 8 | Agents | ✅ Done | 7 agents in `agents/` |
| 9 | Orchestrator | ✅ Done | **LangGraph** `workflows/orchestrator.py` |
| 10 | Main CLI + samples | ✅ Done | `main.py`, `tests/sample_emails.json`, Gmail pipeline |
| 11 | Scenario tests | ✅ Done | `check_scenarios.py` (fast, rule-based) |
| 12 | Interview docs | ✅ Done | `docs/` pack + demo guide |
| — | pytest suite | ⏳ Optional | Formal `tests/test_*.py` not required for demo |

---

## 3. Recent enhancements (May 2026)

### 3.1 Data & API correctness

| Change | Files |
|--------|--------|
| Balance/card/statement values from **PostgreSQL** only (no hardcoded amounts in replies) | `repository.py`, `response_builder.py` |
| **Customer name** in balance, card, and statement sections | `get_account_balance`, `get_card_transactions`, `get_statement` |
| Statements mapped: `statements` → `accounts` → `customers` | `seed_data.sql`, `repository.py` |
| **5 card transactions** for card `4567XXXX8901` (Scenario 2) | `seed_data.sql`, `scripts/patch_card_seed.sql` |
| Statements for John (`1234567890`) and Jane (`9876543210`) | `seed_data.sql`, `scripts/patch_statements_seed.sql` |

### 3.2 Intent & entity handling

| Change | Files |
|--------|--------|
| **Multi-intent**: LLM prompt + `_ensure_multi_intents()` merges rule-based detection when LLM returns one intent | `intent_classification.txt`, `llm_service.py` |
| **"Below account"** + account on next line | `entity_extraction.py` |
| **"Last N transactions of my credit card"** → `transaction_count` | `extract_card_transaction_count()` |
| LLM **int account numbers** coerced to string (`normalize_entity_value`) | `entity_extraction.py` — fixes Gmail `TypeError` |
| Anti-hallucination: strip LLM entities not in email | `align_request_entities()` |

### 3.3 Response generation

| Change | Files |
|--------|--------|
| **Template-first** for card, statement, invalid account; LLM only for safe balance-only emails | `response_generation.py` |
| Opening line **before** detail sections (spec order) | `response_builder.py` |
| Invalid account: **"not registered with our bank"** (no fake balance) | `response_builder.py` |
| Partial failure: balance + invalid card message (Scenario 5) | `response_builder.py` |
| Filter API results by validation (no balance for wrong account) | `filter_api_results_by_validation()` |
| Strip LLM preamble ("Here is a polite response…") | `clean_customer_email_body()` |
| Fixed `response_generation.txt` `{XXXX7890}` format crash | `prompts/response_generation.txt` |

### 3.4 Gmail & entry point

| Command | Purpose |
|---------|---------|
| `python main.py` | All 5 sample scenarios |
| `python main.py --scenario scenario_4_multi_intent` | Single scenario |
| `python main.py --gmail` | Process unread Gmail |
| `python main.py --gmail --send` | Process + SMTP reply |
| `python main.py --gmail --send --mark-read` | + mark read |
| `process_gmail.py` | Thin wrapper → `main.py --gmail` |

---

## 4. What exists today (file by file)

### 4.1 Configuration

| File | Purpose |
|------|---------|
| `config/settings.yaml` | LLM, APIs, logging, Gmail (`allowed_senders`), database (port 5433) |
| `.env` | Secrets — **not committed** |
| `.env.example` | Template including `DATABASE_URL`, `OLLAMA_BASE_URL` |
| `utils/config_loader.py` | Loads YAML + env; builds `database.url` |

---

### 4.2 Data models (`models/`)

| Model | Used for |
|-------|----------|
| `IntentType` | `balance_enquiry`, `card_usage`, `statement_request`, `unknown` |
| `SentimentType` | `neutral`, `positive`, `negative`, `urgent` |
| `EmailInput` | Incoming email (subject, body, sender, message_id) |
| `ExtractedRequest` | One intent + entities (multi-intent = list) |
| `ProcessingResult` | Final pipeline output |

---

### 4.3 Utilities (`utils/`)

| File | Purpose |
|------|---------|
| `email_processor.py` | Clean/preprocess email text |
| `entity_extraction.py` | Account/card/period extraction; LLM alignment; `normalize_entity_value` |
| `masking.py` | Mask account/card in responses |
| `response_builder.py` | Spec-style reply from API + validation data |
| `gmail_reader.py` | IMAP fetch |
| `gmail_sender.py` | SMTP reply |
| `gmail_pipeline.py` | Unread → orchestrator → optional send |
| `logging_config.py` | `logs/app.log` + `logs/audit.log` |
| `config_loader.py` | Central settings |

---

### 4.4 Database (`database/`)

**Schema chain:** `customers` ← `accounts` ← `statements`  
**Cards:** `customers` ← `cards` ← `card_transactions`

| Function | API / scenario |
|----------|----------------|
| `validate_account()` | Validate Account — Scenarios 1, 3, 4, 5 |
| `validate_card()` | Validate Card — Scenarios 2, 4, 5 |
| `get_account_balance()` | Balance — Scenario 1, 4, 5 |
| `get_card_transactions()` | Card usage — Scenario 2, 4 |
| `get_statement()` | Statement — Scenario 3 (+ customer_id mapping) |
| `get_customer_report()` | Full profile (bonus) |

**Seed data:**

| Type | Valid | Invalid (tests) |
|------|--------|-----------------|
| Account | `1234567890` (John Doe), `9876543210` (Jane Smith) | `12345`, others |
| Card | `4567XXXX8901`, `4567890123456789`, `987654321` | `999999999` |
| Statement | `April 2026` for accounts above | other periods |

---

### 4.5 Agents + LangGraph (`agents/`, `workflows/`)

| Agent | Role |
|-------|------|
| Email Understanding | Preprocess + LLM summary |
| Intent Classification | Multi-intent + entities (LLM + rule supplement) |
| Sentiment Analysis | Tone + escalation |
| Validation | Account/card via API |
| API Selection | Balance / transactions / statement (parallel `asyncio.gather`) |
| Response Generation | Template-first; LLM optional for balance-only |
| Audit | JSON audit log |

**Orchestrator:** `AgentOrchestrator` — linear LangGraph; in-process API client by default (`apis/factory.py`).

---

### 4.6 Verification scripts

| Script | What it tests |
|--------|----------------|
| `check_scenarios.py` | **Fast** scenarios 1–5 + entity fixes (recommended) |
| `check_database.py` | PostgreSQL + repository |
| `check_api.py` | Mock FastAPI |
| `check_client.py` | HTTP client |
| `check_llm.py` | LLM + rules |
| `check_orchestrator.py` | Full graph (slow with Ollama) |
| `check_response_sample.py` | Scenario 5 template |
| `main.py` | CLI + Gmail |

---

## 5. Business scenarios — all working

| # | Scenario | Intents | APIs | Response highlights |
|---|----------|---------|------|-------------------|
| 1 | Balance | `balance_enquiry` | validate + balance | John Doe, INR 1,25,000, masked account |
| 2 | Card (5 txns) | `card_usage` | validate + transactions | All 5 merchants from DB |
| 3 | Statement | `statement_request` | validate + statement | Below account line; reference + URL |
| 4 | Multi-intent | balance + card | 2 validates + 2 APIs | Balance + card sections in one email |
| 5 | Partial failure | balance + card | balance OK; card invalid | Balance shown; card validation message |

**Quick test:**

```powershell
python check_scenarios.py
python main.py --scenario scenario_4_multi_intent
```

---

## 6. How to run

### 6.1 One-time setup

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — Gmail, DATABASE_URL, OLLAMA_BASE_URL
```

### 6.2 Infrastructure

```powershell
docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3
```

**Existing DB missing new seed rows?**

```powershell
Get-Content scripts\patch_card_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db
Get-Content scripts\patch_statements_seed.sql | docker exec -i banking_postgres psql -U banking_user -d banking_db
```

### 6.3 Verification (fast → full)

```powershell
python check_scenarios.py          # ~30s, no Ollama required
python check_database.py
python main.py                     # all sample emails
python main.py --gmail --send      # production Gmail flow
```

---

## 7. Current folder structure

```
CustomerEnquiry_AutomationTask/
├── agents/              # 7 LangGraph agents + state.py, base.py
├── apis/                # mock_banking, client, factory, dependencies
├── config/settings.yaml
├── database/            # connection, models, repository, seed_data.sql
├── docs/                # interview documentation pack
├── models/schemas.py
├── prompts/             # 4 LLM templates
├── scripts/             # ollama setup, patch_card_seed.sql, patch_statements_seed.sql
├── tests/sample_emails.json
├── utils/               # email, entity_extraction, gmail_*, response_builder, masking
├── workflows/           # llm_service.py, orchestrator.py
├── check_*.py           # verification scripts
├── main.py              # CLI entry (samples + Gmail)
├── process_gmail.py       # → main.py --gmail
├── docker-compose.yml   # postgres + ollama
├── README.md
└── PROGRESS.md
```

---

## 8. Architecture (current)

```text
Gmail IMAP (optional)     ✅
    ↓
main.py / AgentOrchestrator (LangGraph)
    ↓
Email Understanding → Intent (+ multi-intent merge) → Sentiment
    ↓
Validation → API Selection (balance / card / statement)
    ↓
Response (template-first, DB values) → Audit
    ↓
Gmail SMTP reply (optional)
    ↓
PostgreSQL (:5433)  ←  repository.py
Ollama (:11434)     ←  llm_service.py (optional; rules fallback)
```

---

## 9. Security notes

- Never commit `.env`
- Gmail: App Password only; `allowed_senders` in `settings.yaml`
- Mask account/card in customer responses
- LLM cannot invent balances when template path is used

---

## 10. Interview documentation

**[docs/PROJECT_COMPLETE_GUIDE.md](docs/PROJECT_COMPLETE_GUIDE.md)** — **full walkthrough (flows, functions, easy language)**  
**[docs/README.md](docs/README.md)** — index  
**[docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md)** — 2–3 minute pitch  
**[docs/07_DEMONSTRATION_GUIDE.md](docs/07_DEMONSTRATION_GUIDE.md)** — live demo script

---

## 11. Quick command reference

```powershell
.\venv\Scripts\Activate.ps1
docker compose up -d postgres ollama
python check_scenarios.py
python main.py
python main.py --gmail --send
uvicorn apis.mock_banking:app --reload --port 8000   # optional live API
```
