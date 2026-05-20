# Low-Level Design (LLD)

**Project:** Customer Enquiry Automation System

---

## 1. Module structure

```text
CustomerEnquiry_AutomationTask/
├── config/settings.yaml       # Non-secret defaults
├── models/schemas.py          # Pydantic domain models
├── utils/                     # Cross-cutting utilities
├── database/                  # Persistence layer
├── apis/                      # Integration layer
├── agents/                    # LangGraph agent nodes (Step 8 — planned)
├── workflows/                 # llm_service.py ✅; orchestrator.py (Step 9)
├── prompts/                   # LLM prompt templates ✅ (Step 7)
├── tests/                     # Sample emails + pytest (Step 10–11)
├── logs/                      # Runtime logs
└── docs/                      # This documentation
```

---

## 2. Domain models (`models/schemas.py`)

### 2.1 Enums

| Enum | Values |
|------|--------|
| `IntentType` | `balance_enquiry`, `card_usage`, `statement_request`, `unknown` |
| `SentimentType` | `neutral`, `positive`, `negative`, `urgent` |

### 2.2 Core models

| Model | Fields (key) | Producer | Consumer |
|-------|----------------|----------|----------|
| `EmailInput` | subject, body, sender, message_id | Gmail / CLI | Orchestrator entry |
| `ExtractedRequest` | intent, account_number, card_number, period, tx_count | Intent agent | Validation, API selection |
| `SentimentResult` | sentiment, is_escalation, reasoning | Sentiment agent | Response agent |
| `ValidationResult` | entity_type, value, valid, customer_name | Validation agent | API selection, response |
| `APICallPlan` | api_name, endpoint, payload, parallel_group | API selection agent | API execution |
| `APIExecutionResult` | api_name, success, data, error | API client | Response agent |
| `ProcessingResult` | Full pipeline output | Orchestrator | CLI / audit |

---

## 3. Database design

### 3.1 ER diagram (logical)

```text
customers (1) ──< accounts (N)
customers (1) ──< cards (N)
cards (1) ──< card_transactions (N)
accounts (1) ──< statements (N)
```

### 3.2 Tables

| Table | Key columns |
|-------|-------------|
| `customers` | id, full_name, email |
| `accounts` | account_number (unique), available_balance, currency |
| `cards` | card_number (unique) |
| `card_transactions` | txn_date, merchant, amount |
| `statements` | period, reference, download_url |

### 3.3 Repository pattern (`database/repository.py`)

All SQL isolated here. FastAPI and future batch jobs call repository **only** via APIs in production-style flow; repository is used directly inside FastAPI handlers for mock core banking.

| Function | SQL operation |
|----------|---------------|
| `validate_account` | SELECT account + customer |
| `validate_card` | SELECT card + customer |
| `get_account_balance` | SELECT balance |
| `get_card_transactions` | SELECT transactions ORDER BY date DESC LIMIT n |
| `get_statement` | JOIN account + statement by period |
| `get_customer_report` | Multi-join profile report |

---

## 4. API layer

### 4.1 FastAPI (`apis/mock_banking.py`)

- **Dependency injection:** `get_db()` yields SQLAlchemy session per request (`apis/dependencies.py`).
- **Error model:** 404 for missing account/card/statement; 200 with `INVALID` for validation endpoints.

### 4.2 HTTP client (`apis/client.py`)

- **Class:** `BankingAPIClient`
- **Returns:** `APIExecutionResult` (never raises on 404 — sets `success=False`)
- **Used by:** Validation agent (via API), API selection agent

---

## 5. Utilities

| Module | Function | Detail |
|--------|----------|--------|
| `email_processor` | `preprocess_email()` | Strip HTML, normalize whitespace |
| `masking` | `mask_account()`, `mask_card()` | Show last 4 digits |
| `logging_config` | `setup_logging()`, `get_audit_logger()` | Rotating files |
| `gmail_reader` | `fetch_emails()`, `diagnose_inbox()` | IMAP SSL |
| `config_loader` | `load_settings()` | YAML + `.env` override |
| `response_builder` | `build_response_email()` | Spec Section 12 format; masking |

---

## 6. LLM service (`workflows/llm_service.py`) — ✅ Step 6

| Method | Output | Prompt file |
|--------|--------|-------------|
| `understand_email()` | `EmailUnderstanding` | `email_summary.txt` |
| `classify_intents()` | `list[ExtractedRequest]` | `intent_classification.txt` |
| `analyze_sentiment()` | `SentimentResult` | `sentiment_analysis.txt` |
| `generate_response()` | `str` or None | `response_generation.txt` |

- **Primary:** LangChain `ChatOllama` → `OLLAMA_BASE_URL` (default `http://localhost:11434`)
- **Fallback:** Rule-based keywords/regex when Ollama offline (`fallback_to_rules: true`)
- **Test:** `python check_llm.py`
- **Ollama Docker:** [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md)

Agents (Step 8) call this service — they do not embed prompts directly.

---

## 7. LangGraph workflow state (planned — Step 9)

```python
class WorkflowState(TypedDict, total=False):
    email: EmailInput
    email_id: str
    cleaned_text: str
    summary: str
    extracted_requests: list[ExtractedRequest]
    intents: list[IntentType]
    sentiment: SentimentResult
    validation_results: list[ValidationResult]
    api_results: list[APIExecutionResult]
    response_email: str
    audit_trail: list[str]
```

Each agent: `def run(state: WorkflowState) -> WorkflowState`

---

## 8. API decision engine (logic)

```text
FOR each ExtractedRequest in extracted_requests:
    IF intent == balance_enquiry AND account valid:
        PLAN get_balance (parallel_group++)
    IF intent == card_usage AND card valid:
        PLAN get_transactions (same group if independent)
    IF intent == statement_request AND account valid:
        PLAN get_statement
Execute each parallel_group with asyncio.gather
```

Invalid entities → no API plan → failure message in response only.

---

## 9. Sequence diagram — single balance email

```text
Customer → Gmail → fetch_emails → EmailInput
    → LangGraph.start
    → understand (preprocess + summary)
    → classify_intent (LLM/rules → balance_enquiry, account=1234567890)
    → sentiment (neutral)
    → validate (API validate_account → VALID)
    → execute_apis (API balance → 125000 INR)
    → generate_response (masked XXXX7890)
    → audit (write audit.log)
    → ProcessingResult
```

---

## 10. Configuration

| Source | Keys |
|--------|------|
| `settings.yaml` | llm, apis, logging, email, gmail, database |
| `.env` | Secrets, DATABASE_URL, GMAIL_*, OLLAMA_* |

Database port **5433** on host avoids conflict with local PostgreSQL on 5432.

---

## 11. Related documents

- Architecture → [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md)  
- LangGraph → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)  
- APIs → [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md)
