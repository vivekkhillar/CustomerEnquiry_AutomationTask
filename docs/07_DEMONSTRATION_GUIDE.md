# Demonstration Guide

For interview **live demo** — covers all required demonstration points.

---

## 1. Pre-demo setup (10 minutes before)

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Database + Ollama (LLM)
docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3   # first time only
python check_database.py
python check_llm.py

# APIs (Terminal A)
uvicorn apis.mock_banking:app --reload --port 8000
```

See [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md) if native Ollama is not installed.

Open in browser: **http://127.0.0.1:8000/docs**

---

## 2. Demonstration checklist (spec)

| Required demo | How to show | Script / tool |
|---------------|-------------|---------------|
| **End-to-end workflow** | Email → agents → APIs → response | `main.py` (Step 10) or walk LangGraph doc |
| **Multi-intent handling** | Scenario 4 email → 2 API calls | `check_llm.py` + `check_client.py` |
| **Partial validation failure** | Valid balance + invalid card | `check_response_sample.py` or Scenario 5 below |
| **Response generation** | Masked account, professional tone | `response_builder` / LLM `generate_response()` |
| **LLM intent + sentiment** | LangChain + Ollama or rules | `python check_llm.py` |
| **API orchestration** | Validate → balance / transactions | `check_api.py` or live Swagger |

---

## 3. Scenario-by-scenario demo script

### Scenario 1 — Account balance

**Say:** “Customer asks for savings balance.”

**Email text:**

```text
Please provide my savings account balance for account number 1234567890.
```

**Swagger / API:**

1. `POST /api/v1/validate/account` → `VALID`, John Doe  
2. `POST /api/v1/account/balance` → INR 125,000  

**Expected response email (after agents):**

```text
Account Number: XXXX7890
Available Balance: INR 1,25,000
```

---

### Scenario 2 — Credit card transactions

**Email:**

```text
Please share my last 5 credit card transactions for card 4567XXXX8901.
```

**API:** `POST /api/v1/card/transactions` with `"limit": 5`

---

### Scenario 3 — Statement request

**Email:**

```text
Kindly send my bank statement for April 2026 for account 1234567890.
```

**API:** `POST /api/v1/account/statement` with period `April 2026`

---

### Scenario 4 — Multiple requests (multi-intent + API orchestration)

**Email:**

```text
Please share my account balance for account 1234567890 and also send last 3
transactions of my credit card 987654321.
```

**Say:** “Intent agent returns **two** `ExtractedRequest` objects. API agent runs balance and transaction calls — parallel groups in LangGraph.”

**Live API demo:**

```powershell
python check_client.py
```

Show both `get_balance` and `get_transactions` success in output.

---

### Scenario 5 — Partial validation failure

**Email:**

```text
Please provide balance for account 1234567890 and card transactions for card 999999999.
```

**Say:** “Account validates; card `999999999` is not in database.”

**API demo:**

1. `validate/account` → VALID  
2. `validate/card` → INVALID  
3. `account/balance` → success  
4. `card/transactions` → not called (agents skip invalid card)

**Expected response excerpt:**

```text
Account Balance: ... INR 1,25,000 ...
Credit Card Request:
The credit card number provided could not be validated. Kindly recheck ...
```

---

## 4. Gmail integration demo (optional)

```powershell
python check_unread_emails.py
```

**Say:** “Production emails arrive via IMAP; we preprocess and pass `EmailInput` into the LangGraph orchestrator.”

---

## 5. LangGraph architecture demo (whiteboard / doc)

Open [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md):

1. Show 7 agents as nodes  
2. Show `WorkflowState` fields  
3. Explain Scenario 5 does not stop graph early — response node handles partial success  

---

## 6. Database demo (optional)

```powershell
docker exec -it banking_postgres psql -U banking_user -d banking_db -c "SELECT * FROM customers;"
```

**Say:** “Customer details are authoritative in PostgreSQL; APIs are the only interface for agents.”

---

## 7. Customer report demo

**API:** `POST /api/v1/customer/report` with account `1234567890`

Shows full profile — good for “customer detailed report” questions.

---

## 8. Troubleshooting during demo

| Issue | Quick fix |
|-------|-----------|
| API connection refused | Start uvicorn OR use `check_api.py` without server |
| DB auth failed | Use port **5433** in DATABASE_URL |
| Gmail empty | `allowed_senders: []` or mark mail unread |
| Ollama offline | `docker compose up -d ollama` or rule-based fallback (`check_llm.py` still passes) |
| Ollama model missing | `docker exec banking_ollama ollama pull llama3` |

---

## 9. Closing statement for interviewer

> “We have completed the **data plane** (Postgres, APIs, HTTP client), **email ingestion**, and the **LLM layer** (LangChain + Ollama with rule fallback, verified via `check_llm.py`). The **LangGraph agent layer** is fully designed and next — seven specialized agents orchestrated with LLaMA 3, REST-only banking access, multi-intent and partial-failure handling, and audited masked responses.”

---

## 10. Related documents

- Interview pitch → [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md)  
- APIs → [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md)  
- LangGraph → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)
