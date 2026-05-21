# Complete Project Guide — Customer Enquiry Automation

**Who is this for?** Anyone who wants to understand **what this project does**, **how files connect**, and **which function runs first** — written in simple language.

**Related docs:** [README.md](../README.md) · [PROGRESS.md](../PROGRESS.md) · [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)

---

## 1. What problem does this project solve?

Banks get customer emails like:

- “What is my balance for account 1234567890?”
- “Send my last 5 card transactions for card 4567XXXX8901.”
- “Send my statement for April 2026.”
- “Give me balance **and** card transactions in one email.”

A human would read the email, check the account/card in the banking system, and write a polite reply.

**This project automates that** using:

1. **Email** (Gmail or sample text)
2. **AI (LLaMA via Ollama)** to understand intent and tone
3. **Rules + regex** when AI is offline or to fix missing intents
4. **PostgreSQL** for real customer/account/card/statement data
5. **Mock banking APIs** (FastAPI) that read from the database
6. **Seven small “agents”** connected by **LangGraph** in a fixed order
7. A **professional reply email** back to the customer

---

## 2. Big picture (one picture in your head)

```mermaid
flowchart TB
    subgraph input [How email enters]
        A[Gmail IMAP or main.py samples]
    end

    subgraph brain [LangGraph - 7 agents in order]
        B1[1 Understand email]
        B2[2 Classify intent + extract numbers]
        B3[3 Sentiment]
        B4[4 Validate account/card]
        B5[5 Call banking APIs]
        B6[6 Build reply]
        B7[7 Audit log]
    end

    subgraph data [Data layer]
        C[FastAPI mock APIs]
        D[(PostgreSQL)]
    end

    subgraph output [How reply leaves]
        E[Response text]
        F[Gmail SMTP optional]
    end

    A --> B1 --> B2 --> B3 --> B4 --> B5 --> B6 --> B7
    B5 --> C --> D
    B6 --> E --> F
```

**Important rule:** Agents never talk to the database directly. They only call **HTTP-style banking APIs**, and those APIs use `database/repository.py`.

---

## 3. How do you start the program?

Everything begins at **`main.py`**.

| You run | What happens |
|---------|----------------|
| `python main.py` | Loads all 5 sample emails from `tests/sample_emails.json` and processes each one |
| `python main.py --scenario scenario_1_balance` | Processes one sample |
| `python main.py --text "..."` | Processes custom text |
| `python main.py --gmail` | Reads **unread** Gmail and processes each |
| `python main.py --gmail --send` | Same + **sends reply** by SMTP |

### 3.1 What `main()` does (first functions called)

```
main()
  ├── load_settings()          → config/settings.yaml + .env
  ├── setup_logging()          → logs/app.log, logs/audit.log
  ├── AgentOrchestrator(...)   → builds LLM + API client + LangGraph
  └── run_one() OR run_gmail_inbox()
        └── orchestrator.process_email(email)
```

**File:** `main.py`  
**Orchestrator:** `workflows/orchestrator.py` → class `AgentOrchestrator`

---

## 4. Gmail path (optional)

If you use `--gmail`, flow is:

```
main()
  └── run_gmail_inbox()                    [utils/gmail_pipeline.py]
        ├── fetch_emails()                   [utils/gmail_reader.py]
        │     └── IMAP login → UNREAD messages → list[EmailInput]
        └── for each email:
              ├── orchestrator.process_email(email)
              ├── print result.response_email
              └── if --send:
                    send_reply_email()       [utils/gmail_sender.py]
                    └── optional mark_gmail_as_read()
```

**`EmailInput`** (in `models/schemas.py`) is the standard shape everywhere:

- `subject`, `body`, `sender`, optional `message_id`

---

## 5. The heart: `AgentOrchestrator.process_email()`

**File:** `workflows/orchestrator.py`

This is the **single front door** for processing one email.

```python
def process_email(self, email: EmailInput) -> ProcessingResult:
    initial = {"email": email, "audit_trail": []}
    final = self._graph.invoke(initial)   # LangGraph runs all 7 agents
    return self._to_processing_result(final)
```

### 5.1 What gets created when orchestrator starts

When you create `AgentOrchestrator(settings)`:

| Step | What is created | File |
|------|-----------------|------|
| 1 | `LLMService(settings)` | `workflows/llm_service.py` |
| 2 | `create_banking_client(...)` | `apis/factory.py` |
| 3 | Seven agent objects | `agents/*.py` |
| 4 | LangGraph compiled graph | `_build_graph()` |

**API client modes:**

- **Default (`use_live_api=False`):** Calls FastAPI **inside the same Python process** (no need to run uvicorn). Still needs **Postgres running**.
- **`--live`:** Calls `http://127.0.0.1:8000` (you must run uvicorn yourself).

---

## 6. LangGraph: agent order (always the same)

LangGraph is a **pipeline**. Each step is one agent. State is a shared dictionary called **`WorkflowState`**.

**File:** `agents/state.py`

| Order | Graph node name | Agent class | Main job |
|-------|-----------------|-------------|----------|
| 1 | `understand` | `EmailUnderstandingAgent` | Clean text + short summary |
| 2 | `classify_intent` | `IntentClassificationAgent` | What customer wants + account/card numbers |
| 3 | `analyze_sentiment` | `SentimentAnalysisAgent` | neutral / urgent / negative |
| 4 | `validate` | `ValidationAgent` | Check account/card exist in bank DB |
| 5 | `execute_apis` | `APISelectionAgent` | Get balance / transactions / statement |
| 6 | `generate_response` | `ResponseGenerationAgent` | Write “Dear Customer…” email |
| 7 | `audit` | `AuditLoggingAgent` | Save JSON line to `logs/audit.log` |

Edges are **linear** (no branching):  
`understand → classify_intent → analyze_sentiment → validate → execute_apis → generate_response → audit → END`

Each agent’s `run(state)` returns a **partial update** (new fields + audit line). LangGraph **merges** them into `WorkflowState`.

---

## 7. Agent 1 — Email Understanding (step by step)

**File:** `agents/email_understanding.py`

```
EmailUnderstandingAgent.run(state)
  ├── read state["email"]                    # EmailInput
  ├── preprocess_email(subject, body)      # utils/email_processor.py
  │     └── returns cleaned_text (no HTML, trimmed)
  ├── llm.understand_email(...)            # workflows/llm_service.py
  │     ├── tries Ollama + prompt email_summary.txt
  │     └── else uses first 200 chars as summary
  └── returns to state:
        email_id, cleaned_text, summary, audit_trail
```

**Why it matters:** Later agents read `cleaned_text`, not raw HTML.

---

## 8. Agent 2 — Intent Classification (step by step)

**File:** `agents/intent_classification.py`

```
IntentClassificationAgent.run(state)
  └── llm.classify_intents(cleaned_text)
        ├── builds prompt from intent_classification.txt
        ├── _invoke_json() → Ollama returns JSON list of intents
        ├── _parse_intents() → list[ExtractedRequest]
        │     ├── normalize_entity_value()   # int → string
        │     └── align_request_entities()   # utils/entity_extraction.py
        ├── _ensure_multi_intents()          # if LLM missed second intent, rules add it
        └── if Ollama fails → _rule_based_intents()
```

### 8.1 What is an `ExtractedRequest`?

One **request** inside the email. Example email with balance + card → **two** objects:

| Field | Example |
|-------|---------|
| `intent` | `balance_enquiry` or `card_usage` or `statement_request` |
| `account_number` | `1234567890` |
| `card_number` | `987654321` |
| `statement_period` | `April 2026` |
| `transaction_count` | `3` (for “last 3 transactions”) |

**File:** `models/schemas.py` → `ExtractedRequest`, `IntentType`

### 8.2 Entity extraction (very important)

**File:** `utils/entity_extraction.py`

| Function | What it does |
|----------|----------------|
| `extract_account_numbers(text)` | Finds account after “for account …”, not card digits |
| `extract_card_numbers(text, accounts)` | Finds card after “for card …”, 9–16 digits, masked cards |
| `align_request_entities(...)` | Fixes LLM mistakes; only keeps numbers that appear in email |
| `normalize_entity_value(...)` | Converts JSON number `1234567890` to string |
| `_ensure_multi_intents(...)` | Adds `card_usage` if email says “and also send card…” but LLM only returned balance |

This stops wrong replies (e.g. showing card number `9999999999` as an account error).

---

## 9. Agent 3 — Sentiment Analysis

**File:** `agents/sentiment.py`

```
SentimentAnalysisAgent.run(state)
  └── llm.analyze_sentiment(cleaned_text)
        ├── prompt sentiment_analysis.txt → JSON
        └── fallback _rule_based_sentiment()  # urgent/negative keywords
```

Returns `SentimentResult`: `sentiment`, `is_escalation`, `reasoning`.

Used later: urgent emails get an extra line at the top of the reply.

---

## 10. Agent 4 — Validation

**File:** `agents/validation.py`

```
ValidationAgent.run(state)
  └── _validate_all(extracted_requests, cleaned_text)
        for each account_number / card_number on requests:
          ├── api_client.validate_account(number)
          └── api_client.validate_card(number)
        returns list[ValidationResult]
```

Each `ValidationResult` has:

- `entity_type`: `"account"` or `"card"`
- `value`: the number
- `valid`: True/False
- `customer_name`: from DB if valid

**Note:** Validation only runs numbers **attached to intents**, not every random digit in the email.

### 10.1 What happens inside validate API

```
BankingAPIClient.validate_account()
  └── POST /api/v1/validate/account
        └── apis/mock_banking.py
              └── repository.validate_account(session, number)
                    └── SELECT account + customer from PostgreSQL
```

Same pattern for card.

---

## 11. Agent 5 — API Selection (banking data)

**File:** `agents/api_selection.py`

```
APISelectionAgent.run(state)
  └── _execute_all(extracted_requests, validation_results)
        for each ExtractedRequest:
          if balance_enquiry AND account valid:
            → get_balance(account_number)
          if card_usage AND card valid:
            → get_transactions(card_number, transaction_count)
          if statement_request AND account valid:
            → get_statement(account_number, period)
        asyncio.gather(...)   # parallel API calls
        returns list[APIExecutionResult]
```

| Intent | API path | Repository function | DB tables used |
|--------|----------|---------------------|----------------|
| Balance | `/api/v1/account/balance` | `get_account_balance()` | `accounts`, `customers` |
| Card | `/api/v1/card/transactions` | `get_card_transactions()` | `cards`, `card_transactions`, `customers` |
| Statement | `/api/v1/account/statement` | `get_statement()` | `statements`, `accounts`, `customers` |

If card is **invalid**, card API is **not called** (Scenario 5 partial failure).

---

## 12. Database relationships (easy view)

```
customers
   ├── accounts (account_number, balance)
   │      └── statements (period, reference, download_url)
   └── cards (card_number)
          └── card_transactions (date, merchant, amount)
```

**Example seed data:**

| Customer | Account | Card |
|----------|---------|------|
| John Doe | `1234567890` (INR 1,25,000) | `4567XXXX8901` |
| Jane Smith | `9876543210` | `987654321` |

**File:** `database/seed_data.sql` (runs when Docker Postgres starts first time)

**All SQL lives in:** `database/repository.py`  
**ORM models:** `database/models.py`

---

## 13. Agent 6 — Response Generation

**File:** `agents/response_generation.py`

```
ResponseGenerationAgent.run(state)
  ├── build_response_email(...)     # utils/response_builder.py  ← ALWAYS runs first
  └── optionally LLM draft ONLY if:
        balance intent only, no invalid customer account, no card/statement intent
```

### 13.1 What `build_response_email()` does

**File:** `utils/response_builder.py`

1. `filter_api_results_by_validation()` — only show balance for **validated** account, etc.
2. Opening line: “We have processed…” or “partially processed…” or “Thank you for contacting us”
3. For each successful API result, add a section:
   - **Account Balance** — customer name, masked account, INR amount from DB
   - **Credit Card Transactions** — list all transactions from DB
   - **Bank Statement** — period, reference, download link
4. If card invalid → **Credit Card Request** error (with masked card number)
5. If account invalid → **Account Request** error (with masked account)
6. Closing: “Thank you, Customer Support Team”

**Masking:** `utils/masking.py` — e.g. `1234567890` → `XXXX7890`

---

## 14. Agent 7 — Audit

**File:** `agents/audit.py`

Writes one JSON line per email to `logs/audit.log`:

- intents, sentiment, API success/fail, validation, audit_trail messages

Good for demos and debugging.

---

## 15. LLM service (shared brain)

**File:** `workflows/llm_service.py` — class `LLMService`

| Method | Used by agent | Prompt file |
|--------|---------------|-------------|
| `understand_email()` | Email Understanding | `prompts/email_summary.txt` |
| `classify_intents()` | Intent Classification | `prompts/intent_classification.txt` |
| `analyze_sentiment()` | Sentiment | `prompts/sentiment_analysis.txt` |
| `generate_response()` | Response (optional) | `prompts/response_generation.txt` |

**Ollama:** `config/settings.yaml` → `llm.base_url` (default `http://localhost:11434`)

**If Ollama is down:** `fallback_to_rules: true` → keyword/regex logic still works.

---

## 16. API layer (three files)

| File | Role |
|------|------|
| `apis/mock_banking.py` | FastAPI routes (validate, balance, card, statement) |
| `apis/dependencies.py` | Opens SQLAlchemy session per request |
| `apis/client.py` | `BankingAPIClient` — agents call this |
| `apis/factory.py` | In-process vs live HTTP client |

**Flow for one balance call:**

```
APISelectionAgent
  → BankingAPIClient.get_balance("1234567890")
    → POST /api/v1/account/balance
      → mock_banking.get_balance()
        → repository.get_account_balance(session, "1234567890")
          → PostgreSQL
```

---

## 17. Configuration

| Source | Contents |
|--------|----------|
| `config/settings.yaml` | LLM URL, API URL, Gmail, DB host/port, logging |
| `.env` | Secrets: `GMAIL_*`, `DATABASE_URL`, `OLLAMA_BASE_URL` |
| `utils/config_loader.py` | `load_settings()` merges them |

**Docker:**

- Postgres: `banking_postgres` on port **5433**
- Ollama: `banking_ollama` on port **11434**

---

## 18. Five business scenarios (what to expect)

| # | Sample key | Customer asks | System should |
|---|------------|---------------|---------------|
| 1 | `scenario_1_balance` | Balance for `1234567890` | Show John Doe, INR 1,25,000 |
| 2 | `scenario_2_card` | 5 transactions for `4567XXXX8901` | List 5 merchants from DB |
| 3 | `scenario_3_statement` | Statement April 2026, account on next line | Reference + URL + customer name |
| 4 | `scenario_4_multi_intent` | Balance + card `987654321` | Two intents, two API sections in one reply |
| 5 | `scenario_5_partial_failure` | Valid account + invalid card `999999999` | Balance OK + card error message |

**Test all quickly:**

```powershell
python check_scenarios.py
```

---

## 19. Full function chain (one email, sample mode)

Copy this as your “cheat sheet” when debugging:

```
main()
  load_settings()
  setup_logging()
  AgentOrchestrator.__init__()
    LLMService.__init__()
    create_banking_client()
    _build_graph()  # 7 nodes

  run_one() / process_email()
    LangGraph.invoke({email, audit_trail: []})

    [1] EmailUnderstandingAgent.run
          preprocess_email()
          LLMService.understand_email()

    [2] IntentClassificationAgent.run
          LLMService.classify_intents()
            _invoke_json() / _rule_based_intents()
            _parse_intents() → align_request_entities()
            _ensure_multi_intents()

    [3] SentimentAnalysisAgent.run
          LLMService.analyze_sentiment()

    [4] ValidationAgent.run
          validate_account / validate_card (API → repository)

    [5] APISelectionAgent.run
          get_balance / get_transactions / get_statement (API → repository)

    [6] ResponseGenerationAgent.run
          build_response_email()  # response_builder.py
          optional LLMService.generate_response()

    [7] AuditLoggingAgent.run
          write audit.log

    _to_processing_result() → ProcessingResult
  print response_email
```

---

## 20. Folder map (what each folder is for)

| Folder / file | Plain English |
|---------------|---------------|
| `main.py` | Start button for the whole app |
| `agents/` | The 7 pipeline steps |
| `workflows/` | Orchestrator + LLM service |
| `apis/` | Fake bank REST API + HTTP client |
| `database/` | Postgres tables + SQL queries |
| `models/schemas.py` | Data shapes (email, intent, API result) |
| `utils/` | Helpers: Gmail, masking, entities, reply builder |
| `prompts/` | Text sent to Ollama |
| `tests/sample_emails.json` | Demo emails |
| `check_*.py` | Scripts to test one layer at a time |
| `docs/` | Interview and learning documentation |
| `logs/` | app.log + audit.log |

---

## 21. How to learn the project (suggested order)

1. Read `tests/sample_emails.json` — see what customers send.  
2. Run `python check_database.py` — see DB data.  
3. Run `python check_api.py` — see APIs without agents.  
4. Run `python check_scenarios.py` — full pipeline, fast.  
5. Run `python main.py --scenario scenario_4_multi_intent` — watch console output.  
6. Read `workflows/orchestrator.py` + one agent file at a time in order.  
7. Read `utils/entity_extraction.py` + `utils/response_builder.py` — where many bugs were fixed.  
8. Try `python main.py --gmail --send` with a test email.

---

## 22. Other documentation (shorter / interview focus)

| Document | Best for |
|----------|----------|
| [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md) | 2-minute pitch |
| [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md) | Architecture diagram |
| [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md) | Agent spec + Mermaid |
| [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md) | Live demo script |
| [PROGRESS.md](../PROGRESS.md) | Build status + changelog |

---

## 23. Glossary

| Term | Meaning |
|------|---------|
| **Agent** | One step in the pipeline (a Python class with `run(state)`) |
| **LangGraph** | Library that runs agents in order and passes shared state |
| **Intent** | What the customer wants: balance, card, or statement |
| **Entity** | Account number or card number in the email |
| **Validation** | Checking if account/card exists in bank database |
| **Template-first** | Reply built from code + DB data, not free-form AI text |
| **Seed data** | Test customers/accounts/cards loaded into Postgres on first Docker start |
| **In-process API** | FastAPI called inside same Python process (no separate server) |

---

*This guide reflects the project as of May 2026. For the latest fixes and commands, see [PROGRESS.md](../PROGRESS.md).*
