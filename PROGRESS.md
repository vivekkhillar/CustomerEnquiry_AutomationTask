# Project Progress — Customer Enquiry Automation

This document tracks **what is built**, **how to run it**, and **what comes next**.  
Use it as the single source of truth while building step by step.

**Last updated:** Step 3 complete (config, models, utils, Gmail IMAP)

---

## 1. Project goal (from interview spec)

Build an AI-powered system that:

1. Reads customer banking emails (balance, card usage, statements, multi-intent)
2. Detects intent and sentiment
3. Validates account/card details
4. Calls core banking APIs (mocked)
5. Generates professional reply emails

**Stack (planned):** Python, FastAPI, PostgreSQL, LLaMA 3 (Ollama), LangGraph agents

---

## 2. Overall progress

| Step | Topic | Status | Notes |
|------|--------|--------|--------|
| 1 | Base configuration | ✅ Done | Folders, `venv`, `requirements.txt`, `config/settings.yaml` |
| 2 | Data models | ✅ Done | `models/schemas.py` — Pydantic types for pipeline |
| 3 | Utilities + Gmail | ✅ Done | Preprocess, masking, logging, IMAP reader |
| 3b | PostgreSQL (Docker) | ⏳ Planned | Customer data in DB — next optional step |
| 4 | Mock banking APIs | ⏳ Not started | FastAPI + DB or in-memory data |
| 5 | API HTTP client | ⏳ Not started | `apis/client.py` |
| 6 | LLM service | ⏳ Not started | Ollama + rule fallback |
| 7 | Prompts | ⏳ Not started | Intent, sentiment, response |
| 8 | Agents | ⏳ Not started | 7 agents in `agents/` |
| 9 | Orchestrator | ⏳ Not started | LangGraph workflow |
| 10 | Main CLI + samples | ⏳ Not started | `main.py`, `tests/sample_emails.json` |
| 11 | Tests | ⏳ Not started | Pytest for scenarios 1–5 |
| 12 | Docs + Docker full stack | ⏳ Not started | Architecture, demo |

---

## 3. What exists today (file by file)

### 3.1 Configuration

| File | Purpose |
|------|---------|
| `config/settings.yaml` | LLM, APIs, logging, email masking, Gmail IMAP settings |
| `.env` | Secrets (Gmail App Password, API URLs) — **not committed** |
| `.env.example` | Template for `.env` |
| `utils/config_loader.py` | Loads YAML + overrides from environment variables |

**Important:** `load_dotenv()` reads `.env` from the project root. If `.env` is missing, it falls back to `.env.example`.

**Gmail env variables:**

```env
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
GMAIL_ENABLED=true
```

---

### 3.2 Data models (`models/`)

| Model | Used for |
|-------|----------|
| `IntentType` | `balance_enquiry`, `card_usage`, `statement_request`, `unknown` |
| `SentimentType` | `neutral`, `positive`, `negative`, `urgent` |
| `EmailInput` | Incoming email (subject, body, sender, message_id) |
| `ExtractedRequest` | One intent + entities per request (multi-intent = list) |
| `EmailUnderstanding` | Summary + cleaned text |
| `SentimentResult` | Sentiment + escalation flag |
| `ValidationResult` | Account/card validation outcome |
| `APICallplan` | Which API to call and payload |
| `APIExecutionResult` | API success/failure + data |
| `ProcessingResult` | Final pipeline output |

**Fix applied during Step 2:** Removed wrong `optparse.Option` import; fixed `body` field (was `boody`); corrected `SentimentResult` fields.

---

### 3.3 Utilities (`utils/`)

| File | Purpose |
|------|---------|
| `email_processor.py` | Cleans HTML, whitespace, special chars before NLP/LLM |
| `masking.py` | Masks account/card numbers (e.g. `XXXX7890`) in responses |
| `logging_config.py` | `logs/app.log` (app) + `logs/audit.log` (audit trail) |
| `gmail_reader.py` | Fetches emails via **IMAP** (read inbox) |
| `config_loader.py` | Central settings loader |

**Gmail reader behaviour:**

- `unread_only=True` → IMAP search `UNSEEN`
- `unread_only=False` → IMAP search `ALL` (last N emails)
- `allowed_senders` in `settings.yaml` filters by sender address
- `diagnose_inbox()` — connection test + raw UNSEEN/ALL counts

**IMAP vs SMTP:**

| Protocol | Role |
|----------|------|
| **IMAP** | Read/analyze incoming mail ✅ implemented |
| **SMTP** | Send reply emails ⏳ not implemented yet |

---

### 3.4 Test / check scripts (project root)

| Script | What it tests |
|--------|----------------|
| `check_email_read.py` | Preprocess, masking, logging, optional Gmail fetch |
| `check_unread_emails.py` | Gmail connection, UNSEEN vs ALL counts, sender filter |

---

### 3.5 Logs

| File | Content |
|------|---------|
| `logs/app.log` | General application logs |
| `logs/audit.log` | Audit-style entries (e.g. test runs) |

---

### 3.6 Not built yet (folders from spec)

These folders are in the **target** structure but empty or missing:

```
agents/       ← agentic AI (Step 8)
apis/         ← mock banking FastAPI (Step 4)
prompts/      ← LLM prompts (Step 7)
workflows/    ← LangGraph orchestrator (Step 9)
tests/        ← pytest + sample emails (Step 10)
database/     ← PostgreSQL (Step 3b — planned)
docs/         ← architecture docs (Step 12)
main.py       ← empty — CLI entry (Step 10)
```

---

## 4. Current folder structure (actual)

```
CustomerEnquiry_AutomationTask/
├── config/
│   └── settings.yaml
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
│   ├── .gitkeep
│   ├── app.log
│   └── audit.log
├── check_email_read.py
├── check_unread_emails.py
├── main.py                  (placeholder)
├── requirements.txt
├── .env                     (local only — gitignored)
├── .env.example
├── .gitignore
├── README.md
├── PROGRESS.md              ← this file
└── CustomerEnquiry_AutomationTask.docx
```

---

## 5. How to run (Step 3)

### 5.1 Setup (once)

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env: GMAIL_ENABLED=true, App Password, etc.
```

### 5.2 Gmail prerequisites

1. Google Account → **2-Step Verification** ON  
2. Create **App Password** (not normal Gmail password)  
3. Gmail → Settings → **Enable IMAP**  
4. `GMAIL_ENABLED=true` in `.env`

### 5.3 Test utilities + Gmail

```powershell
python check_email_read.py
python check_unread_emails.py
```

**Expected (Gmail working):**

```text
Env loaded from: ...\.env
Enabled: True
Connected: True
Unread in inbox (UNSEEN): <number>
UNREAD emails after filter: <number>
```

### 5.4 Troubleshooting Gmail

| Symptom | Cause | Fix |
|---------|--------|-----|
| `Gmail skipped` | No `.env` or `GMAIL_ENABLED=false` | Create `.env`, set `GMAIL_ENABLED=true` |
| `Enabled: False` | Env not loaded | Copy `.env.example` → `.env` |
| `Authentication failed` | Wrong password | Use App Password |
| UNSEEN > 0 but fetched = 0 | `allowed_senders` filter | Set `allowed_senders: []` in `settings.yaml` for testing |
| No unread | All mail read | Mark a test email as **unread** in Gmail |

---

## 6. Configuration reference

### `config/settings.yaml` (key sections)

```yaml
llm:          # Ollama / LLaMA — used in Step 6+
apis:         # Mock banking API base URL — Step 4+
logging:      # log level and log_dir
email:        # mask_account_digits, mask_card_digits
gmail:        # IMAP host, folder, max_emails, allowed_senders
```

### Sender filter example

```yaml
allowed_senders: ["vivekkhillar@gmail.com", "jph9952@gmail.com"]
```

Only emails **from** these addresses are processed. Use `[]` to allow all senders during testing.

---

## 7. Business scenarios — mapping to build

| Scenario | Email topic | Built so far | Remaining |
|----------|-------------|--------------|-----------|
| 1 | Account balance | Models + Gmail read | APIs, agents, response |
| 2 | Card transactions | Models + Gmail read | APIs, agents, response |
| 3 | Statement request | Models + Gmail read | APIs, agents, response |
| 4 | Multiple intents | `ExtractedRequest` list | Multi-intent agent logic |
| 5 | Partial validation failure | `ValidationResult` model | Validation agent + APIs |

---

## 8. Planned: PostgreSQL (Step 3b)

You asked to store **customer details** in PostgreSQL via Docker.

**Planned design:**

```text
PostgreSQL (Docker)
    ├── customers
    ├── accounts
    ├── cards
    ├── card_transactions
    └── statements
         ↑
FastAPI mock APIs (Step 4) query DB
         ↑
Agents call APIs (Step 8–9)
```

**Not implemented yet.** See conversation / next guide for `docker-compose.yml` and `database/` module.

---

## 9. Planned end-to-end flow

```text
                    ┌─────────────────┐
                    │  Gmail (IMAP)   │  ✅ Step 3
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │ preprocess_email│  ✅ Step 3
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │ LangGraph       │  ⏳ Steps 8–9
                    │ Agents + LLM    │
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │ FastAPI APIs    │  ⏳ Step 4
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │ PostgreSQL      │  ⏳ Step 3b
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │ Response email  │  ⏳ Step 8
                    │ (mask + audit)  │  ✅ masking/logging
                    └─────────────────┘
```

---

## 10. Dependencies installed (`requirements.txt`)

| Package | Used in step |
|---------|----------------|
| fastapi, uvicorn | Step 4 — APIs |
| httpx | Step 5 — API client |
| pydantic, pydantic-settings | Step 2 — models |
| python-dotenv, pyyaml | Step 1 — config |
| langchain, langchain-community, langgraph | Steps 6–9 |
| ollama | Step 6 — LLM |
| pytest, pytest-asyncio | Step 11 — tests |

**Add later for PostgreSQL:** `sqlalchemy`, `psycopg2-binary`

---

## 11. Security notes

- Never commit `.env` (listed in `.gitignore`)
- Use **Google App Password**, not your main Gmail password
- Mask account/card in customer-facing responses (`utils/masking.py`)
- Rotate App Password if it was ever committed to `.env.example` or Git

---

## 12. Next steps (recommended order)

1. **Step 3b** — PostgreSQL in Docker + seed customer data  
2. **Step 4** — FastAPI mock banking APIs reading from DB  
3. **Step 5** — HTTP client for agents to call APIs  
4. **Steps 6–9** — LLM, prompts, agents, LangGraph orchestrator  
5. **Step 10** — Wire Gmail → orchestrator in `main.py`  
6. **Steps 11–12** — Tests, README, architecture docs  

When ready, say **“done step 3b”** or **“start step 4”** for the next guided implementation.

---

## 13. Quick command reference

```powershell
# Activate environment
.\venv\Scripts\Activate.ps1

# Test Step 3
python check_email_read.py
python check_unread_emails.py

# Future: start mock APIs (Step 4)
# uvicorn apis.mock_banking:app --reload --port 8000

# Future: start PostgreSQL (Step 3b)
# docker compose up -d postgres
```
