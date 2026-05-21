# Development Deliverables

Maps to **Section 9 — Development Deliverables** from the interview specification.

**Last updated:** May 2026 — Steps 1–10 complete; scenario verification via `check_scenarios.py`.

---

## 1. Deliverable checklist

| Deliverable | Location | Status |
|-------------|----------|--------|
| Python source code | Repository root | ✅ Complete |
| Mock APIs | `apis/mock_banking.py` | ✅ Complete |
| LLM integration | `workflows/llm_service.py` | ✅ Complete |
| Prompt templates | `prompts/*.txt` | ✅ Complete |
| Ollama runtime (Docker) | `docker-compose.yml` → `ollama` service | ✅ Complete |
| Agent orchestration | `workflows/orchestrator.py` + `agents/` | ✅ Complete (LangGraph) |
| Sample test emails | `tests/sample_emails.json` | ✅ Complete |
| Scenario verification | `check_scenarios.py` | ✅ Complete |
| Logging framework | `utils/logging_config.py`, `logs/` | ✅ Complete |
| Configuration files | `config/settings.yaml`, `.env.example` | ✅ Complete |
| Gmail integration | `utils/gmail_*.py`, `main.py --gmail` | ✅ Complete |
| README document | `README.md` | ✅ Complete |
| **Documentation** | `docs/` folder | ✅ Updated |
| Formal pytest | `tests/test_*.py` | ⏳ Optional |

---

## 2. Python source code inventory

### 2.1 Core packages

| Package | Files | Purpose |
|---------|-------|---------|
| `models` | `schemas.py` | Domain types |
| `utils` | 10+ modules | Config, email, **entity_extraction**, Gmail, masking, logs, **response_builder** |
| `database` | `connection`, `models`, `repository`, `seed_data.sql` | Postgres layer |
| `apis` | `mock_banking`, `dependencies`, `client`, **factory** | REST + in-process client |
| `workflows` | `llm_service.py`, `orchestrator.py` | LLM + LangGraph |
| `agents` | 7 agents + `state.py`, `base.py` | Pipeline nodes |
| `prompts` | 4 × `.txt` | LLM templates |

### 2.2 Entry points & scripts

| File | Purpose |
|------|---------|
| `main.py` | CLI: samples, `--scenario`, `--gmail`, `--send` |
| `process_gmail.py` | Wrapper → `main.py --gmail` |
| `check_scenarios.py` | Fast business scenario tests |
| `check_*.py` | Per-layer verification |
| `scripts/patch_card_seed.sql` | Add 5 card txns to existing DB |
| `scripts/patch_statements_seed.sql` | Add Jane statement row |
| `scripts/setup_ollama_docker.ps1` | Ollama Docker setup |

---

## 3. Mock APIs

- **Implementation:** FastAPI application  
- **Persistence:** PostgreSQL via SQLAlchemy repository  
- **Spec:** [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md)  
- **Test:** `python check_api.py` or in-process via `main.py`

---

## 4. LLM integration ✅

| Component | Technology |
|-----------|------------|
| Runtime | Ollama (Docker `banking_ollama` or native) |
| Model | `llama3` (configurable) |
| Wrapper | LangChain `ChatOllama` |
| Fallback | Rule-based regex/keywords |
| Multi-intent | `_ensure_multi_intents()` after LLM parse |
| Entity safety | `normalize_entity_value()`, `align_request_entities()` |

**Verification:** `python check_llm.py`, `python check_scenarios.py`

---

## 5. Agent orchestration (LangGraph) ✅

| Component | Description |
|-----------|-------------|
| Framework | LangGraph `StateGraph` |
| Entry | `AgentOrchestrator.process_email(EmailInput)` |
| State | `WorkflowState` (TypedDict + audit reducer) |
| Docs | [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md) |

Agents delegate NLP to `LLMService`. Response agent uses **template-first** for card/statement paths.

---

## 6. Sample test emails ✅

**File:** `tests/sample_emails.json`

| ID | Scenario |
|----|----------|
| `scenario_1_balance` | Balance — `1234567890` |
| `scenario_2_card` | Card — `4567XXXX8901`, 5 transactions |
| `scenario_3_statement` | Statement — April 2026, below account |
| `scenario_4_multi_intent` | Balance + card `987654321`, 3 txns |
| `scenario_5_partial_failure` | Valid balance + invalid card `999999999` |

---

## 7. Logging framework

| Log | Path | Content |
|-----|------|---------|
| Application | `logs/app.log` | INFO from all modules |
| Audit | `logs/audit.log` | Per-email JSON: intents, API calls, trail |

**Audit agent:** Appends structured JSON per processed email.

---

## 8. Verification scripts

| Script | Command |
|--------|---------|
| `check_scenarios.py` | **Recommended** — all scenarios, fast |
| `check_database.py` | Postgres + repository |
| `check_api.py` | Mock APIs |
| `check_client.py` | HTTP client |
| `check_llm.py` | LLM + rules |
| `check_orchestrator.py` | Full graph (slow with Ollama) |
| `main.py` | End-to-end demo |

---

## 9. Related documents

- Build progress → [../PROGRESS.md](../PROGRESS.md)  
- Demo → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)  
- Ollama Docker → [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md)
