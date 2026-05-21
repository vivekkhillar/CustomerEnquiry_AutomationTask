# Assumptions and Limitations

**Last updated:** May 2026

---

## 1. Assumptions (explicit)

| # | Assumption | Impact |
|---|------------|--------|
| A1 | Core banking is **mocked** via FastAPI, not a real CBS | No SWIFT, no live ledger |
| A2 | Customer master data lives in **PostgreSQL** with seed data | Scenarios 1–5; statements linked via `accounts` → `customers` |
| A3 | **Authentication** between client and API is omitted | Add API keys/JWT in production |
| A4 | Email **receiving** via Gmail IMAP or CLI samples; **sending** via SMTP when `--send` | Real Gmail App Password required |
| A5 | **LLaMA 3** runs via Ollama (Docker or native on :11434) | Rule-based fallback always available |
| A6 | **English** emails only in v1 | Multi-language listed as optional enhancement |
| A7 | One email processed **independently** per run | No thread/conversation memory |
| A8 | Account numbers are **10 digits**, cards **9–16** chars in test data | Regex/LLM tuned accordingly |
| A9 | **No real PII** in repository — fictional names (John Doe, Jane Smith) | GDPR-style handling not fully modeled |
| A10 | Docker Postgres on host port **5433** | Avoids clash with local Postgres on 5432 |
| A11 | Customer replies use **template + DB** for card/statement; LLM may draft balance-only emails | Prevents invented balances or truncated transaction lists |

---

## 2. Limitations

### 2.1 Functional

| Limitation | Description | Mitigation in project |
|------------|-------------|---------------------|
| L1 | No real core banking | By design | Mock FastAPI + Postgres |
| L2 | No OCR on attachments | Text-only emails | Optional Tesseract step |
| L3 | No RAG policy lookup | Responses use API data only | FAISS + policy PDFs (future) |
| L4 | Sender filter on Gmail | `allowed_senders` in settings | Empty list processes all senders |
| L5 | LLM may return single intent for multi-intent email | Prompt + `_ensure_multi_intents()` | Rule supplement adds missing intents |

### 2.2 Technical

| Limitation | Description |
|------------|-------------|
| L6 | LLM output not 100% deterministic | Rule-based fallback; template-first responses |
| L7 | Single-machine deployment | No K8s/queue in v1 |
| L8 | `check_orchestrator.py` slow with Ollama | Use `check_scenarios.py` for fast CI-style checks |
| L9 | Seed SQL runs only on first Docker volume init | Use `scripts/patch_*.sql` on existing DBs |

### 2.3 Security (assessment scope)

| Topic | Status |
|-------|--------|
| Secrets in `.env` | Not committed |
| Response masking | Last 4 digits visible |
| LLM hallucination guard | Entities must appear in email; API results filtered by validation |
| Audit trail | `logs/audit.log` JSON entries per email |

---

## 3. Out of scope (per spec optional items)

- Real-time fraud scoring  
- Human-in-the-loop approval UI  
- Multi-tenant bank configuration  
- Attachment parsing (PDF statements)  

---

## 4. Production hardening (talking points)

> “For production I would add: API authentication, encrypted secrets, rate limiting, idempotent email processing, dead-letter queue, monitoring (Prometheus), and pen-tested LLM prompt guardrails — we already template card/statement replies and bind balances to validated accounts.”
