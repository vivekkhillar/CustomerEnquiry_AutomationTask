# Agent Workflow Document — LangGraph Orchestration

**Framework:** [LangGraph](https://langchain-ai.github.io/langgraph/) (agentic state machine on top of LangChain)  
**LLM:** LLaMA 3 via Ollama  
**Status:** Steps **6–9 complete** — `llm_service.py`, `agents/`, `workflows/orchestrator.py`. Run: `python main.py` or `python check_orchestrator.py`.

---

## 1. Why LangGraph (not only CrewAI or plain scripts)

| Requirement | LangGraph benefit |
|-------------|-------------------|
| Multiple agents in sequence | Explicit **directed graph** of nodes |
| Shared context (email, intents, API results) | **Typed state** object passed every step |
| Audit / replay | State contains `audit_trail` |
| Partial failure (Scenario 5) | State accumulates mixed success/failure before response node |
| Interview clarity | Easy diagram: nodes = agents, edges = flow |
| Future branching | Can add conditional edges (e.g. escalation → human review) |

**CrewAI** is role-based teamwork; **LangGraph** gives finer control over state and order — better fit for a **fixed banking pipeline** with validation gates.

---

## 2. Agent roster (7 agents)

| # | Agent | Responsibility | Input (from state) | Output (to state) |
|---|--------|----------------|--------------------|-------------------|
| 1 | **Email Understanding** | Preprocess + summarize | `email` | `cleaned_text`, `summary` |
| 2 | **Intent Classification** | Detect intent(s) + entities | `cleaned_text` | `extracted_requests`, `intents` |
| 3 | **Sentiment Analysis** | Tone + escalation | `cleaned_text` | `sentiment` |
| 4 | **Validation** | Validate account/card via API | `extracted_requests` | `validation_results` |
| 5 | **API Selection & Execution** | Plan + call banking APIs | requests + validations | `api_results` |
| 6 | **Response Generation** | Draft customer email | summary, sentiment, API results | `response_email` |
| 7 | **Audit / Logging** | Persist decisions | full state | `audit_trail` (append) |

Entity extraction is combined with **Intent Classification** (LLM JSON output); a separate Entity agent is optional.

---

## 3. LangGraph topology

```text
                    ENTRY
                      │
                      ▼
              ┌───────────────┐
              │  understand   │  EmailUnderstandingAgent
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │classify_intent│  IntentClassificationAgent (LLM + rules)
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │analyze_sentiment│ SentimentAnalysisAgent
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │   validate    │  ValidationAgent → BankingAPIClient
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │ execute_apis  │  APISelectionAgent (parallel groups)
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │generate_response│ ResponseGenerationAgent (LLM + template)
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │     audit     │  AuditLoggingAgent
              └───────┬───────┘
                      ▼
                     END
```

### 3.1 Mermaid diagram (for slides)

```mermaid
flowchart TD
    A[Incoming Email] --> B[understand]
    B --> C[classify_intent]
    C --> D[analyze_sentiment]
    D --> E[validate]
    E --> F[execute_apis]
    F --> G[generate_response]
    G --> H[audit]
    H --> I[Final Email Response]
    E -.->|HTTP| API[FastAPI Mock Banking]
    API -.-> DB[(PostgreSQL)]
    C -.-> LLM[LLaMA 3 / Ollama]
    G -.-> LLM
```

---

## 4. LangGraph implementation pattern (planned code)

**File:** `workflows/orchestrator.py`

```python
from langgraph.graph import StateGraph, END

graph = StateGraph(WorkflowState)
graph.add_node("understand", email_agent.run)
graph.add_node("classify_intent", intent_agent.run)
graph.add_node("analyze_sentiment", sentiment_agent.run)
graph.add_node("validate", validation_agent.run)
graph.add_node("execute_apis", api_agent.run)
graph.add_node("generate_response", response_agent.run)
graph.add_node("audit", audit_agent.run)

graph.set_entry_point("understand")
graph.add_edge("understand", "classify_intent")
graph.add_edge("classify_intent", "analyze_sentiment")
graph.add_edge("analyze_sentiment", "validate")
graph.add_edge("validate", "execute_apis")
graph.add_edge("execute_apis", "generate_response")
graph.add_edge("generate_response", "audit")
graph.add_edge("audit", END)

app = graph.compile()
result = app.invoke(initial_state)
```

---

## 5. Agent implementation pattern

**File:** `agents/base.py`

```python
class BaseAgent:
    name: str
    audit_trail: list[str]

    def log(self, message: str): ...
    def run(self, state: dict) -> dict: ...  # abstract
```

Each agent in `agents/<name>.py` implements `run()` — mutates and returns state.

---

## 6. LLM integration per agent

| Agent | LLM use | Fallback |
|-------|---------|----------|
| Email Understanding | Optional 2-line summary | First 200 chars of cleaned text |
| Intent Classification | JSON intents + entities | Regex keywords + account/card patterns |
| Sentiment | JSON sentiment + escalation | Keyword lists (urgent, angry, polite) |
| Validation | No LLM | API only |
| API Selection | No LLM | Rule-based plan from intents + validation |
| Response Generation | Optional LLM draft (balance-only) | **Template-first** from `response_builder` + DB (`api_results`) |
| Audit | No LLM | JSON log line |

**Service:** `workflows/llm_service.py` — `ChatOllama(model="llama3")` + prompt files in `prompts/`.

---

## 7. Multi-intent handling (Scenario 4)

**Email:**

> Please share my account balance for account 1234567890 and also send last 3 transactions of my credit card 987654321.

**Implementation notes (May 2026):**

- Prompt `intent_classification.txt` requires **multiple objects** in `intents` array when email uses “and also”.
- If LLM returns only one intent, `LLMService._ensure_multi_intents()` adds missing intents from rule-based detection.
- Card `transaction_count` parsed via `extract_card_transaction_count()` (e.g. “last 3 transactions” → 3).

**Intent agent output (expected):**

```json
{
  "intents": [
    { "intent": "balance_enquiry", "account_number": "1234567890" },
    { "intent": "card_usage", "card_number": "987654321", "transaction_count": 3 }
  ]
}
```

**API agent:**

- `parallel_group=0`: validate + balance  
- `parallel_group=1`: validate + transactions  
- Groups run sequentially; calls **within** a group use `asyncio.gather`.

**Response agent:** Single email combining balance block + transaction list.

---

## 8. Partial validation failure (Scenario 5)

**Email:**

> Balance for account 1234567890 and card transactions for card 999999999.

| Step | Result |
|------|--------|
| Validate account | VALID |
| Validate card | INVALID |
| API plan | Balance API only (no card API) |
| Response | Balance shown + “card could not be validated…” |

State carries **both** `validation_results` and partial `api_results` — LangGraph does not abort early.

---

## 9. API orchestration inside API Selection Agent

```text
1. Build list[APICallPlan] from extracted_requests
2. Skip plans where validation.valid == False
3. Group by parallel_group id
4. FOR each group:
       asyncio.gather(client.get_balance(...), client.get_transactions(...))
5. Append all APIExecutionResult to state.api_results
```

Uses **`BankingAPIClient`** (`apis/client.py`) — never `database.repository` from agents.

---

## 10. Audit agent

Writes structured JSON to `logs/audit.log`:

```json
{
  "email_id": "abc123",
  "intents": ["balance_enquiry", "card_usage"],
  "sentiment": "neutral",
  "api_calls": [{"api": "balance", "success": true}],
  "audit_trail": ["[intent_classification] Detected 2 intents", "..."]
}
```

---

## 11. File layout (current vs planned)

```text
prompts/                          ✅ Step 7
├── intent_classification.txt
├── sentiment_analysis.txt
├── response_generation.txt
└── email_summary.txt

workflows/
├── llm_service.py                ✅ Step 6 — used by agent nodes
└── orchestrator.py               ⏳ Step 9 — LangGraph compile + AgentOrchestrator

utils/
└── response_builder.py           ✅ Template replies (Scenario 5)

agents/                           ⏳ Step 8
├── base.py
├── email_understanding.py
├── intent_classification.py
├── sentiment.py
├── validation.py
├── api_selection.py
├── response_generation.py
└── audit.py
```

---

## 12. Future LangGraph enhancements

| Enhancement | LangGraph feature |
|-------------|-----------------|
| Human-in-the-loop | `interrupt_before=["generate_response"]` |
| Escalation routing | Conditional edge from sentiment node |
| Retry on API failure | Subgraph with retry policy |
| Confidence scoring | Extra node updating state.confidence |

---

## 13. Related documents

- Architecture → [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md)  
- LLD state models → [02_LOW_LEVEL_DESIGN.md](02_LOW_LEVEL_DESIGN.md)  
- Demo script → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)
