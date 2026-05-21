# Interview Expected Deliverables — How to Explain This Project

**Purpose:** This document maps **Section 9 — Expected Deliverables** and the **interview task summary** from the specification to **your repository**. Use it as a script when presenting to interviewers.

**Companion docs:** [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md) (short pitch) · [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md) (live demo) · [PROJECT_COMPLETE_GUIDE.md](PROJECT_COMPLETE_GUIDE.md) (technical deep dive)

---

## 1. Two-minute opening (memorize this)

> “I built an **AI-powered banking email automation system**. Customers send emails asking for balance, card transactions, or statements — sometimes **more than one request in a single email**.
>
> The system **reads the email** (Gmail or samples), uses **LLaMA 3 via Ollama and LangChain** to understand intent and sentiment, **extracts account and card numbers** from the text, **validates** them against **PostgreSQL**, calls **mock core banking REST APIs**, and generates a **professional reply** with masked numbers.
>
> It handles **multi-intent** emails and **partial failures** — for example, valid account balance plus an invalid card number — in one response. The design is **modular**: seven **LangGraph agents**, separate API layer, repository pattern for data, config-driven deployment, and full **audit logging**.”

Then say: *“I can walk through architecture, live demo, or code — whatever you prefer.”*

---

## 2. Documentation deliverables — what to show and what to say

| Spec requirement | Your document | Open this file | How to explain (30–60 seconds each) |
|------------------|---------------|----------------|-------------------------------------|
| **Solution architecture** | High-level layers, tech stack, deployment | [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md) | “Email enters from Gmail or CLI → **LangGraph agent pipeline** → **FastAPI mock banking** → **PostgreSQL**. LLM is optional with rule-based fallback. Agents never touch the DB directly — only APIs.” |
| **Low-level design** | Modules, classes, DB schema, sequences | [02_LOW_LEVEL_DESIGN.md](02_LOW_LEVEL_DESIGN.md) | “I split **models, utils, database, apis, agents, workflows**. Pydantic types carry state between agents. SQL is isolated in **repository.py** so APIs stay thin.” |
| **API specifications** | REST contracts, request/response JSON | [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md) | “Five core endpoints: validate account, validate card, balance, card transactions, statement — plus health and bonus customer report. Open **Swagger** at `:8000/docs` if uvicorn is running.” |
| **Agent workflow document** | LangGraph nodes, state, scenarios | [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md) | “**Seven agents** in a fixed graph: understand → intent → sentiment → validate → APIs → response → audit. Shared **WorkflowState** holds email, intents, validation, API results, final reply.” |
| **Assumptions and limitations** | Scope, security, mocks | [05_ASSUMPTIONS_AND_LIMITATIONS.md](05_ASSUMPTIONS_AND_LIMITATIONS.md) | “Core banking is mocked; Gmail read/send works; production would add auth, queues, and stricter LLM guardrails. I use **template-first replies** for card/statement so amounts always come from the database.” |

**One line for the panel:**  
*“All five documentation items are under `docs/`, indexed in `docs/README.md`.”*

---

## 3. Development deliverables — map to code

| Spec requirement | Where it lives | Status | How to explain |
|------------------|----------------|--------|----------------|
| **Python source code** | Whole repo: `agents/`, `workflows/`, `apis/`, `database/`, `utils/`, `models/` | ✅ | “Python 3.11+, typed with Pydantic, async API client, LangGraph orchestration.” |
| **Mock APIs** | `apis/mock_banking.py` + `database/repository.py` | ✅ | “FastAPI mimics core banking; data comes from Postgres seed, not hardcoded dicts.” |
| **LLM integration** | `workflows/llm_service.py` + `prompts/*.txt` | ✅ | “LangChain **ChatOllama** for summary, intent JSON, sentiment, optional reply draft. **Rule fallback** if Ollama is down.” |
| **Agent orchestration** | `workflows/orchestrator.py` + `agents/*.py` | ✅ | “**LangGraph StateGraph** — modular agents, auditable linear pipeline, easy to add branches later.” |
| **Sample test emails** | `tests/sample_emails.json` | ✅ | “Five scenarios matching the spec: balance, card, statement, multi-intent, partial failure.” |
| **Logging framework** | `utils/logging_config.py`, `logs/app.log`, `logs/audit.log` | ✅ | “Application logs for debugging; **audit agent** writes JSON per email with intents and API outcomes.” |
| **Configuration files** | `config/settings.yaml`, `.env.example` | ✅ | “Non-secrets in YAML; secrets in `.env`. Database URL, Ollama URL, Gmail, API timeout.” |
| **README document** | [README.md](../README.md) | ✅ | “Quick start, structure, links to all docs and run commands.” |

**Extra (not always required but strengthens your story):**

| Extra | Location | Why mention it |
|-------|----------|----------------|
| Entity extraction / anti-hallucination | `utils/entity_extraction.py` | “Account and card numbers only from email text; multi-intent merge when LLM returns one intent.” |
| Response templates | `utils/response_builder.py` | “Spec-format replies; DB-driven balance and transaction lines.” |
| Gmail pipeline | `main.py --gmail --send` | “End-to-end like production: IMAP in, SMTP reply out.” |
| Verification | `check_scenarios.py` | “Fast proof all five business scenarios pass.” |

Detail inventory: [06_DEVELOPMENT_DELIVERABLES.md](06_DEVELOPMENT_DELIVERABLES.md)

---

## 4. Interview task summary — capability by capability

The spec says the system must be capable of the items below. Use this table when they ask *“did you cover X?”*

| Required capability | How you implemented it | File(s) to point at | One sentence proof |
|---------------------|------------------------|---------------------|------------------|
| **Understanding customer emails** | Preprocess + LLM summary | `email_understanding.py`, `email_processor.py` | Agent 1 cleans HTML and summarizes the email. |
| **Detecting multiple intents** | LLM JSON + `_ensure_multi_intents()` | `llm_service.py`, `intent_classification.txt` | Scenario 4: balance + card in one email → two `ExtractedRequest` objects. |
| **Sentiment analysis** | LLM + keyword fallback | `sentiment.py`, `sentiment_analysis.txt` | Urgent/negative adds empathy line in reply. |
| **Extracting banking entities** | Regex + alignment | `entity_extraction.py` | Account after “for account”, card after “for card”; int JSON coerced to string. |
| **Calling appropriate backend APIs** | API Selection agent | `api_selection.py`, `apis/client.py` | Only calls balance/card/statement APIs when validation passed. |
| **Handling partial failures** | Skip invalid APIs + template errors | `response_builder.py`, scenario 5 | Valid balance shown; invalid card gets validation message, no fake transactions. |
| **Generating professional response emails** | Template-first + masking | `response_generation.py`, `masking.py` | “Dear Customer…”, INR format, XXXX7890 style masking. |
| **Python, APIs, LLMs, LLaMA, Agentic AI** | Full stack | `orchestrator.py`, Ollama Docker | LangGraph = agentic orchestration; LLaMA via Ollama. |
| **Scalability, modularity, production-ready** | Layers + config + audit | `docs/01`, `factory.py`, `audit.py` | Stateless agents per email; swap mock API URL for real core; horizontal scale behind queue (future). |

---

## 5. Demonstration — what they ask you to show

| Demo point | What interviewer wants to see | Command / action | What to say while it runs |
|------------|------------------------------|------------------|---------------------------|
| **End-to-end workflow** | Email in → reply out | `python main.py --scenario scenario_1_balance` or `python main.py --gmail --send` | “One email goes through all seven agents; output is the customer reply and audit trail.” |
| **Multi-intent handling** | Two requests, two API calls, one email | `python main.py --scenario scenario_4_multi_intent` | “Intent agent returns balance + card; API agent fetches both; response has two sections.” |
| **Partial validation failure** | Success + error in same reply | `python main.py --scenario scenario_5_partial_failure` | “Account validates → balance API runs. Card invalid → transactions API skipped → clear card error text.” |
| **Response generation** | Professional tone, masked IDs, DB amounts | Show output of scenario 1 or 5 | “Amounts from API/DB, not invented by LLM; template for card/statement paths.” |
| **API orchestration** | Validate then call correct APIs | `python check_api.py` or Swagger `:8000/docs` | “Validate gate before balance/transactions; async parallel calls in API agent.” |

**Fast pre-demo (2 minutes before interview):**

```powershell
docker compose up -d postgres ollama
python check_scenarios.py
```

**Optional impressive demo:** Gmail real inbox with `--gmail --send` (have one unread test email ready).

Full script: [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)

---

## 6. Suggested presentation flow (15–20 minutes)

Use this order unless the interviewer directs you:

| Step | Time | You do | Document / command |
|------|------|--------|-------------------|
| 1 | 2 min | Opening pitch | Section 1 above |
| 2 | 3 min | Architecture diagram | [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md) — draw or screen-share |
| 3 | 3 min | Agent workflow | [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md) — 7 boxes |
| 4 | 5 min | Live demo | `check_scenarios.py` then `main.py --scenario scenario_4_multi_intent` and `scenario_5_partial_failure` |
| 5 | 2 min | API + DB | Swagger or `check_database.py` — show John Doe / 1234567890 |
| 6 | 2 min | Assumptions + production path | [05_ASSUMPTIONS_AND_LIMITATIONS.md](05_ASSUMPTIONS_AND_LIMITATIONS.md) |
| 7 | Q&A | — | [PROJECT_COMPLETE_GUIDE.md](PROJECT_COMPLETE_GUIDE.md) for deep questions |

---

## 7. Sound bites for common interview questions

### “Why LangGraph and not just one big LLM prompt?”

> “Banking needs **deterministic steps**: validate before balance, never invent account numbers, audit every step. LangGraph gives a **clear pipeline** and **shared state**; each agent has one job. I can test validation and APIs without calling the LLM.”

### “How do you handle multi-intent?”

> “The intent prompt asks for **multiple JSON objects**. If the LLM returns only one, **`_ensure_multi_intents`** adds the second intent using rules — e.g. ‘balance and also card transactions’. The API agent runs **both** calls and the response builder **merges** sections.”

### “How do you handle partial failure?”

> “Validation runs first. The API agent **does not call** card transactions if the card is invalid. The response agent still succeeds partially: **balance block from DB** plus **card validation message** — Scenario 5.”

### “Is the LLM trusted for balances?”

> “**No** for card and statement — **template-first** from API results. For balance-only emails, LLM can draft wording but we **reject** replies that invent amounts. Numbers always trace to **PostgreSQL** via mock APIs.”

### “How is this production-ready?”

> “**Modular layers**, config externalized, structured logging and audit, masked PII in replies, API abstraction (swap mock for real core), Dockerized dependencies. Next steps: auth, idempotent email processing, queue workers, monitoring.”

### “What did you assume?”

> “Mock core banking, English emails, single-email processing, test seed data. Documented honestly in assumptions doc — no overclaiming real bank integration.”

---

## 8. Checklist before the interview

Print or tick mentally:

- [ ] Docker: `postgres` + `ollama` running; `llama3` pulled  
- [ ] `python check_scenarios.py` — all pass  
- [ ] Know path to all **5 documentation** files in `docs/`  
- [ ] Can open **01** (architecture) and **04** (agents) quickly  
- [ ] Prepared sample email for **scenario 4** and **scenario 5** wording  
- [ ] If Gmail demo: one **unread** email, `allowed_senders` configured  
- [ ] `.env` not shared; explain App Password + masking  
- [ ] [README.md](../README.md) and [PROGRESS.md](../PROGRESS.md) open as backup  

---

## 9. Quick reference — spec section → file

```
Section 9 Documentation
  ├── Solution architecture    → docs/01_SOLUTION_ARCHITECTURE.md
  ├── Low-level design         → docs/02_LOW_LEVEL_DESIGN.md
  ├── API specifications       → docs/03_API_SPECIFICATION.md
  ├── Agent workflow           → docs/04_AGENT_WORKFLOW_LANGGRAPH.md
  └── Assumptions & limits     → docs/05_ASSUMPTIONS_AND_LIMITATIONS.md

Section 9 Development
  ├── Python + agents          → agents/, workflows/, utils/, models/
  ├── Mock APIs                → apis/mock_banking.py
  ├── LLM                      → workflows/llm_service.py, prompts/
  ├── Orchestration            → workflows/orchestrator.py
  ├── Sample emails            → tests/sample_emails.json
  ├── Logging                  → utils/logging_config.py, logs/
  ├── Config                   → config/settings.yaml, .env.example
  └── README                   → README.md

Demonstration
  └── Live script              → docs/07_DEMONSTRATION_GUIDE.md
                                 + python main.py / check_scenarios.py

Learn everything in depth
  └── docs/PROJECT_COMPLETE_GUIDE.md
```

---

## 10. Closing line for the panel

> “Every item in Section 9 — five documentation artifacts, eight development deliverables, and all five demonstration points — is implemented in this repository with traceable code, sample scenarios, and verification scripts. I’m happy to go deeper into any layer: agents, APIs, data model, or LLM safety.”

---

*Classification: Internal — assessment project. Mock data only; do not use real customer credentials in demos.*
