# Demonstration Guide

For interview **live demo** — covers all required demonstration points.

**Last updated:** May 2026 — full LangGraph + Gmail pipeline.

---

## 1. Pre-demo setup (10 minutes before)

```powershell
cd "c:\Users\Vivek\GIT Projects\CustomerEnquiry_AutomationTask"
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3   # first time only
python check_database.py
python check_scenarios.py   # fast — all 5 scenarios

# Optional: live API Swagger
uvicorn apis.mock_banking:app --reload --port 8000
```

See [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md). Open: **http://127.0.0.1:8000/docs**

---

## 2. Demonstration checklist (spec)

| Required demo | How to show | Command |
|---------------|-------------|---------|
| **End-to-end workflow** | Email → agents → APIs → response | `python main.py` |
| **Multi-intent handling** | Scenario 4 — 2 intents, 2 APIs | `python main.py --scenario scenario_4_multi_intent` |
| **Partial validation failure** | Scenario 5 | `python main.py --scenario scenario_5_partial_failure` |
| **Response generation** | Masked account, DB amounts, customer names | Any scenario output |
| **LLM intent + sentiment** | Ollama or rules | `python check_llm.py` |
| **Gmail integration** | IMAP + SMTP reply | `python main.py --gmail --send` |

---

## 3. Scenario-by-scenario demo script

### Scenario 1 — Account balance

```text
Please provide my savings account balance for account number 1234567890.
```

**APIs:** validate account → balance  
**Response:** John Doe, XXXX7890, INR 1,25,000 (from DB)

```powershell
python main.py --scenario scenario_1_balance
```

---

### Scenario 2 — Credit card transactions

```text
Please share my last 5 credit card transactions for card 4567XXXX8901.
```

**API:** `POST /api/v1/card/transactions` with `"limit": 5`  
**Response:** All 5 transactions listed (Amazon, Flipkart, Swiggy, Uber, DMart)

```powershell
python main.py --scenario scenario_2_card
```

---

### Scenario 3 — Statement request

```text
Kindly send my bank statement for April 2026 for below account
1234567890
```

**API:** `POST /api/v1/account/statement`  
**Response:** Customer name, period, reference, download URL (statements → accounts → customers)

```powershell
python main.py --scenario scenario_3_statement
```

---

### Scenario 4 — Multiple requests (multi-intent)

```text
Please share my account balance for account 1234567890 and also send last 3
transactions of my credit card 987654321.
```

**Say:** “Intent agent returns **two** `ExtractedRequest` objects. If the LLM returns only one, `_ensure_multi_intents()` adds the missing intent from rules. API agent runs balance + card calls in parallel.”

```powershell
python main.py --scenario scenario_4_multi_intent
```

**Expected:** Both `balance_enquiry` and `card_usage` in logs; reply has Account Balance + Credit Card Transactions.

---

### Scenario 5 — Partial validation failure

```text
Please provide balance for account 1234567890 and card transactions for card 999999999.
```

**Say:** “Account validates; card `999999999` is INVALID — balance API runs, card transactions skipped.”

```powershell
python main.py --scenario scenario_5_partial_failure
```

---

## 4. Gmail integration demo

```powershell
# .env: GMAIL_ADDRESS, GMAIL_APP_PASSWORD
# settings.yaml: allowed_senders (or [] for all)
python main.py --gmail
python main.py --gmail --send
python main.py --gmail --send --mark-read
```

**Say:** “Unread emails are fetched via IMAP, processed by LangGraph, and replies sent via SMTP to the original sender.”

---

## 5. LangGraph architecture demo

Open [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md):

1. Show 7 agents as nodes  
2. Show `WorkflowState` fields  
3. Explain template-first response for card/statement  
4. Scenario 5 — response node handles partial success  

---

## 6. Database demo (optional)

```powershell
docker exec -it banking_postgres psql -U banking_user -d banking_db -c "
  SELECT c.full_name, a.account_number, s.period, s.reference
  FROM statements s
  JOIN accounts a ON s.account_id = a.id
  JOIN customers c ON a.customer_id = c.id;"
```

---

## 7. Troubleshooting during demo

| Issue | Quick fix |
|-------|-----------|
| API connection refused | Use `main.py` (in-process API) or start uvicorn |
| DB auth failed | Port **5433** in `DATABASE_URL` |
| Only 1 card transaction | Run `scripts/patch_card_seed.sql` |
| Gmail empty | `allowed_senders: []` or mark mail unread |
| Ollama `TypeError` on int account | Fixed — pull latest code (`normalize_entity_value`) |
| Ollama offline | Rule fallback still works — `check_scenarios.py` |
| Multi-intent missed | `_ensure_multi_intents` + updated prompt |

---

## 8. Closing statement for interviewer

> “We have a **complete end-to-end pipeline**: Gmail or sample emails → **seven LangGraph agents** → PostgreSQL-backed mock APIs → **template-driven, DB-accurate** customer replies. It handles **multi-intent**, **partial validation failure**, and **anti-hallucination** entity checks. Verified with `check_scenarios.py` and live `main.py` / Gmail runs.”

---

## 9. Related documents

- Interview pitch → [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md)  
- APIs → [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md)  
- LangGraph → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)  
- Changelog → [../PROGRESS.md](../PROGRESS.md)
