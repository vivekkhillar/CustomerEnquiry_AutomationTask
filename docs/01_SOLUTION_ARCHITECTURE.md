# Solution Architecture Document

**Project:** Customer Enquiry Automation System  
**Classification:** Internal  
**Version:** 1.1 — May 2026 (end-to-end implemented)

---

## 1. Executive summary

An intelligent automation platform that processes inbound customer banking emails, classifies requests, validates identifiers, retrieves data from core systems, and drafts compliant responses — with **multi-intent** and **partial failure** support.

The design follows a **layered architecture** with **agentic orchestration (LangGraph)** at the intelligence layer and **REST APIs** at the integration layer, backed by **PostgreSQL** for customer data.

---

## 2. Business context

### 2.1 Current manual process

1. Agent reads email  
2. Identifies intent and tone  
3. Validates account/card in core systems  
4. Fetches balance / transactions / statements  
5. Drafts reply  

### 2.2 Automated target process

Same steps, executed by a **pipeline of specialized AI agents** with audit logging and masked output.

---

## 3. High-level architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                         CHANNEL LAYER                                    │
│  Gmail (IMAP/SMTP)  │  Sample emails (JSON)  │  CLI main.py            │
└────────────────────────────────┬────────────────────────────────────────┘
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    INTELLIGENCE LAYER (LangGraph)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │   Email      │→ │   Intent +   │→ │  Sentiment   │→ │ Validation  │ │
│  │ Understanding│  │   Entity     │  │   Analysis   │  │   Agent     │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────┬──────┘ │
│                                                                  ▼       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │   Response   │← │     API      │← │  API Select  │← │  (validated)│ │
│  │  Generation  │  │  Execution   │  │    Agent     │  │             │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘ │
│         ▲                                    │                           │
│         └──────────── Audit Agent ───────────┘                           │
│                    LLM: LLaMA 3 via Ollama (LangChain)                   │
└────────────────────────────────┬────────────────────────────────────────┘
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    INTEGRATION LAYER (FastAPI)                           │
│  Validate Account │ Validate Card │ Balance │ Transactions │ Statement │
└────────────────────────────────┬────────────────────────────────────────┘
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    DATA LAYER (PostgreSQL)                               │
│  customers │ accounts │ cards │ card_transactions │ statements        │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Architectural principles

| Principle | Implementation |
|-----------|----------------|
| **Separation of concerns** | Agents do not query SQL; they call HTTP APIs |
| **Agentic modularity** | One agent = one responsibility (SRP) |
| **Stateful orchestration** | LangGraph `WorkflowState` passed node-to-node |
| **Fail partial, succeed partial** | Scenario 5: continue valid APIs, report invalid card |
| **Security by design** | Mask account/card in outbound emails; secrets in `.env` |
| **Auditability** | `logs/audit.log` + agent audit trail in state |
| **Extensibility** | New intent = new enum + prompt + API plan rule |

---

## 5. Technology stack

| Layer | Technology | Status |
|-------|------------|--------|
| Language | Python 3.11+ | ✅ |
| API framework | FastAPI + Uvicorn | ✅ |
| Database | PostgreSQL 16 (Docker) | ✅ |
| ORM | SQLAlchemy 2.x | ✅ |
| LLM | LLaMA 3 (Ollama) | ✅ Step 6 — `workflows/llm_service.py` |
| LLM framework | LangChain (`langchain-ollama`) | ✅ Step 6 |
| **Agent framework** | **LangGraph** | ⏳ Step 9 (designed) |
| HTTP client | httpx (async) | ✅ |
| Email | IMAP (read), SMTP (reply) | ✅ `main.py --gmail --send` |
| Config | YAML + python-dotenv | ✅ |
| Deployment | Docker Compose | ✅ Postgres + **Ollama** |

---

## 6. Non-functional requirements mapping

| NFR | How we address it |
|-----|-------------------|
| **Scalability** | Stateless API + horizontal scale; agents stateless per email |
| **Security** | Masking, no secrets in git, App Password for Gmail |
| **Auditability** | Audit agent + rotating log files |
| **Extensibility** | Plugin-style agents and repository methods |
| **Accuracy** | LLM + rule fallback; validation before API calls |
| **Performance** | Parallel API groups for multi-intent; connection pooling |

---

## 7. Deployment view (development)

```text
[Developer Machine]
    ├── Docker: banking_postgres (:5433)
    ├── Docker: banking_ollama (:11434)   ← llama3 model inside container
    ├── Uvicorn: mock_banking (:8000)
    └── Python: main.py, check_scenarios.py, check_*.py
```

Ollama setup: [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md)

Production would add: API gateway, secrets manager, managed Postgres, queue for email volume.

---

## 8. Related documents

- Low-level design → [02_LOW_LEVEL_DESIGN.md](02_LOW_LEVEL_DESIGN.md)  
- API contracts → [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md)  
- LangGraph agents → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)  
- Demo → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)
