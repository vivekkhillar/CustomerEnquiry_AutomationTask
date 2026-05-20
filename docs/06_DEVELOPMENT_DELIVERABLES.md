# Development Deliverables

Maps to **Section 9 — Development Deliverables** from the interview specification.

**Last updated:** Steps 1–7 complete; LLM verified via `check_llm.py`.

---

## 1. Deliverable checklist

| Deliverable | Location | Status |
|-------------|----------|--------|
| Python source code | Repository root | ✅ Steps 1–7 (partial pipeline) |
| Mock APIs | `apis/mock_banking.py` | ✅ Complete |
| LLM integration | `workflows/llm_service.py` | ✅ Complete (Step 6) |
| Prompt templates | `prompts/*.txt` | ✅ Complete (Step 7) |
| Ollama runtime (Docker) | `docker-compose.yml` → `ollama` service | ✅ Complete |
| Agent orchestration | `workflows/orchestrator.py` + `agents/` | ⏳ Steps 8–9 (LangGraph) |
| Sample test emails | `tests/sample_emails.json` | ⏳ Step 10 |
| Logging framework | `utils/logging_config.py`, `logs/` | ✅ Complete |
| Configuration files | `config/settings.yaml`, `.env.example` | ✅ Complete |
| README document | `README.md` | ✅ Complete |
| **Documentation** | `docs/` folder | ✅ Complete |

---

## 2. Python source code inventory

### 2.1 Implemented modules

| Package | Files | Purpose |
|---------|-------|---------|
| `models` | `schemas.py` | Domain types |
| `utils` | 6 modules | Config, email, Gmail, masking, logs, **response_builder** |
| `database` | `connection`, `models`, `repository`, `seed_data.sql` | Postgres layer |
| `apis` | `mock_banking`, `dependencies`, `client` | REST + HTTP client |
| `workflows` | `llm_service.py` | LangChain + Ollama + rules |
| `prompts` | 4 × `.txt` | LLM templates |

### 2.2 Planned modules (Steps 8–11)

| Package | Files | Purpose |
|---------|-------|---------|
| `workflows` | `orchestrator.py` | LangGraph compile + `AgentOrchestrator` |
| `agents` | 7 agent files + `base.py` | Agent nodes |
| `tests` | `sample_emails.json`, `test_*.py` | Scenarios 1–5 |

---

## 3. Mock APIs

- **Implementation:** FastAPI application  
- **Persistence:** PostgreSQL via SQLAlchemy repository  
- **Spec:** [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md)  
- **Test:** `python check_api.py`

---

## 4. LLM integration ✅

| Component | Technology |
|-----------|------------|
| Runtime | Ollama (Docker `banking_ollama` or native) |
| Model | `llama3` (configurable; e.g. `llama3.2:1b` for faster CPU) |
| Wrapper | LangChain `ChatOllama` (`langchain-ollama`) |
| Config | `settings.yaml` → `llm.*`, `.env` → `OLLAMA_BASE_URL` |
| Fallback | Rule-based regex/keywords in `llm_service.py` |
| Verification | `python check_llm.py` |

**Prompts directory:**

| File | Used by |
|------|---------|
| `intent_classification.txt` | `classify_intents()` |
| `sentiment_analysis.txt` | `analyze_sentiment()` |
| `response_generation.txt` | `generate_response()` |
| `email_summary.txt` | `understand_email()` |

**Docker setup:** [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md)

---

## 5. Agent orchestration (LangGraph) — planned

| Component | Description |
|-----------|-------------|
| Framework | **LangGraph** `StateGraph` |
| Entry | `AgentOrchestrator.process_email(EmailInput)` |
| State | `WorkflowState` (TypedDict) |
| Docs | [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md) |

**Dependency:** `langgraph>=0.0.20` in `requirements.txt`

Agents will delegate NLP to `LLMService` — not duplicate LLM calls.

---

## 6. Sample test emails (planned)

**File:** `tests/sample_emails.json`

| ID | Scenario |
|----|----------|
| scenario_1 | Balance — account `1234567890` |
| scenario_2 | Card — `4567XXXX8901`, 5 transactions |
| scenario_3 | Statement — April 2026 |
| scenario_4 | Multi-intent balance + card |
| scenario_5 | Partial failure — card `999999999` |

**Interim demo:** `check_response_sample.py` exercises Scenario 5 response format.

---

## 7. Logging framework

| Log | Path | Content |
|-----|------|---------|
| Application | `logs/app.log` | INFO from all modules |
| Audit | `logs/audit.log` | Agent decisions, API calls |

**Setup:** `setup_logging(log_dir, level)` from `utils/logging_config.py`

**Audit agent (planned):** JSON lines with email_id, intents, api_calls.

---

## 8. Configuration files

| File | Purpose |
|------|---------|
| `config/settings.yaml` | Default non-secret config |
| `.env.example` | Template for secrets |
| `.env` | Local overrides (gitignored) |

**Loader:** `utils/config_loader.load_settings()`

---

## 9. Verification scripts

| Script | Step | Command |
|--------|------|---------|
| `check_database.py` | 3b | `python check_database.py` |
| `check_api.py` | 4 | `python check_api.py` |
| `check_client.py` | 5 | `python check_client.py` |
| `check_llm.py` | 6–7 | `python check_llm.py` |
| `check_response_sample.py` | — | Scenario 5 response demo |
| `check_unread_emails.py` | 3 | Gmail IMAP |
| `check_email_read.py` | 3 | Utils smoke test |

**Helper:** `scripts/setup_ollama_docker.ps1` — start Ollama + pull `llama3`

---

## 10. Dependencies (`requirements.txt`)

```
fastapi, uvicorn, httpx, pydantic, python-dotenv, pyyaml
langchain, langchain-community, langchain-core, langchain-ollama, langgraph, ollama
sqlalchemy, psycopg2-binary
pytest, pytest-asyncio
```

---

## 11. Related documents

- Build progress → [../PROGRESS.md](../PROGRESS.md)  
- Demo → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)  
- Ollama Docker → [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md)
