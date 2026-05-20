# Assumptions and Limitations

---

## 1. Assumptions (explicit)

| # | Assumption | Impact |
|---|------------|--------|
| A1 | Core banking is **mocked** via FastAPI, not a real CBS | No SWIFT, no live ledger |
| A2 | Customer master data lives in **PostgreSQL** with fixed seed data | Sufficient for demo scenarios 1–5 |
| A3 | **Authentication** between client and API is omitted | Add API keys/JWT in production |
| A4 | Email **receiving** can be simulated (files/CLI) or Gmail IMAP | SMTP reply optional |
| A5 | **LLaMA 3** runs via Ollama (Docker or native on :11434) | No OpenAI/Azure dependency |
| A6 | **English** emails only in v1 | Multi-language listed as optional enhancement |
| A7 | One email processed **independently** per run | No thread/conversation memory |
| A8 | Account numbers are **10 digits**, cards **9–16** chars in test data | Regex/LLM tuned accordingly |
| A9 | **No real PII** in repository — fictional names (John Doe, Jane Smith) | GDPR-style handling not fully modeled |
| A10 | Docker Postgres on host port **5433** | Avoids clash with local Postgres on 5432 |

---

## 2. Limitations

### 2.1 Functional

| Limitation | Description | Mitigation path |
|------------|-------------|-----------------|
| L1 | No real core banking | By design for assessment | Swap mock URLs for real gateway |
| L2 | LangGraph pipeline **not yet coded** (Steps 8–9) | LLM layer ✅ (Steps 6–7); agents next | Implement per `04_AGENT_WORKFLOW_LANGGRAPH.md` |
| L3 | No SMTP outbound | Cannot auto-send Gmail replies | Add `utils/gmail_sender.py` |
| L4 | No OCR on attachments | Text-only emails | Optional Tesseract step |
| L5 | No RAG policy lookup | Responses use API data only | FAISS + policy PDFs |
| L6 | Sender filter on Gmail | `allowed_senders` may drop emails | Empty list for testing |

### 2.2 Technical

| Limitation | Description |
|------------|-------------|
| L7 | LLM output not 100% deterministic | Rule-based fallback when Ollama offline |
| L8 | Single-machine deployment | No K8s/queue in v1 |
| L9 | Synchronous DB session per FastAPI request | Adequate for demo load |
| L10 | `langgraph` / `langchain` version coupling | Pinned in `requirements.txt` |

### 2.3 Security

| Limitation | Description |
|------------|-------------|
| L11 | DB password in `settings.yaml` for dev | Use secrets manager in prod |
| L12 | Gmail App Password in `.env` | Rotate if exposed; never commit |
| L13 | Masking is display-only | Logs should not store full PAN/account |

---

## 3. Out of scope (per spec optional items)

- Voice / omnichannel  
- Real-time monitoring dashboard  
- Human-in-the-loop approval UI  
- Confidence scoring (planned as future LangGraph node)  

---

## 4. Production gaps (honest interview answer)

> “For production I would add: API authentication, encrypted secrets, rate limiting, idempotent email processing, dead-letter queue, monitoring (Prometheus), and pen-tested LLM prompt guardrails.”

---

## 5. Related documents

- Architecture → [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md)  
- LangGraph plan → [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md)
