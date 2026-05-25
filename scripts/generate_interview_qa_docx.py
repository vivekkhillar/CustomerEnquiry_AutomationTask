"""
Generate interview Q&A DOCX with one-liner answers.

Run: pip install python-docx && python scripts/generate_interview_qa_docx.py
Output: docs/CustomerEnquiry_Interview_QA_OneLiners.docx
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt
except ImportError:
    raise SystemExit("Install: pip install python-docx")

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "CustomerEnquiry_Interview_QA_OneLiners.docx"

# (section_title, [(question, one_liner_answer), ...])
QA_SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Opening & Problem Understanding",
        [
            (
                "What problem does this project solve?",
                "It automates replies to banking enquiry emails—balance, card usage, and statements—so customers get fast, accurate responses without manual back-office work.",
            ),
            (
                "Who are the users?",
                "Bank customers sending enquiry emails; internally, operations or a digital channel team that would run this pipeline instead of manual handling.",
            ),
            (
                "What does end-to-end mean here?",
                "Email in (Gmail or sample) → seven LangGraph agents → mock banking APIs → PostgreSQL → professional reply out, optionally via Gmail SMTP.",
            ),
            (
                "What enquiry types are supported?",
                "Account balance, last N card transactions, bank statement request, including multiple types in one email.",
            ),
        ],
    ),
    (
        "Architecture & Design",
        [
            (
                "Explain the high-level architecture.",
                "Layers: email ingestion → LangGraph agents → LLM (optional) → FastAPI mock APIs → repository → PostgreSQL → templated response with masking.",
            ),
            (
                "Why separate agents, APIs, and database?",
                "Modularity and testability—agents orchestrate logic, APIs mimic core banking contracts, and SQL stays isolated in the repository.",
            ),
            (
                "Why don't agents call PostgreSQL directly?",
                "Agents mirror production: they only talk to banking APIs, so swapping mock FastAPI for a real core system does not change agent code.",
            ),
            (
                "What is the repository pattern?",
                "All SQL lives in database/repository.py; FastAPI routes stay thin and call repository methods for balance, cards, and statements.",
            ),
            (
                "How is configuration managed?",
                "Non-secrets in config/settings.yaml; secrets (DB URL, Gmail, Ollama) in .env loaded via utils/config_loader.py.",
            ),
            (
                "Why Pydantic?",
                "Type-safe contracts—EmailInput, ExtractedRequest, ProcessingResult—so each agent step has validated structured data.",
            ),
            (
                "Why FastAPI for mock banking?",
                "Async REST with OpenAPI/Swagger, same style as a real core banking integration.",
            ),
            (
                "Why PostgreSQL?",
                "Realistic persisted customer master data; balances and transactions are never hardcoded in reply text.",
            ),
            (
                "What is --live vs default mode?",
                "Default runs FastAPI in-process via ASGI; --live uses uvicorn on port 8000 for Swagger/Postman demos.",
            ),
        ],
    ),
    (
        "LangGraph & Seven Agents",
        [
            (
                "What is LangGraph and why use it?",
                "A stateful directed graph where each agent is a node and WorkflowState carries email, intents, validation, and API results through a fixed auditable pipeline.",
            ),
            (
                "Name the seven agents in order.",
                "Understand → intent → sentiment → validate → API selection → response → audit (workflows/orchestrator.py).",
            ),
            (
                "What is WorkflowState?",
                "Shared dict passed between LangGraph nodes: email, summary, intents, validation_results, api_results, response_email, audit_trail.",
            ),
            (
                "Why a linear graph with no branches?",
                "Banking steps are sequential—validate before balance—and a linear graph is easy to demo, test, and extend with conditional edges later.",
            ),
            (
                "How would you add a fraud-check agent?",
                "Insert a new node after validation, wire edges in orchestrator.py, and extend WorkflowState with fraud flags—agents stay single-purpose.",
            ),
            (
                "Can you test without the LLM?",
                "Yes—validation and API agents use httpx and rules; check_scenarios.py proves all five business scenarios with rule-based NLP.",
            ),
        ],
    ),
    (
        "LLM, Intent, Sentiment & Entities",
        [
            (
                "Why LLaMA 3 via Ollama?",
                "Runs locally in Docker—no cloud API keys—good for assessment and privacy-sensitive banking prototypes.",
            ),
            (
                "What does LangChain do vs LangGraph?",
                "LangChain wraps Ollama (ChatOllama) and prompts; LangGraph orchestrates the multi-agent pipeline on top.",
            ),
            (
                "What if Ollama is down?",
                "workflows/llm_service.py falls back to rule-based intent, sentiment, and summary so the pipeline still completes.",
            ),
            (
                "How is intent detected?",
                "LLM returns JSON intents from prompts/intent_classification.txt; _ensure_multi_intents() adds a second intent via rules if the LLM misses one.",
            ),
            (
                "How do you handle multi-intent?",
                "Multiple ExtractedRequest objects drive parallel API calls; response_builder merges balance and card sections in one email (scenario 4).",
            ),
            (
                "How does sentiment affect the reply?",
                "Negative or urgent sentiment can add an empathy line in the template; classification uses LLM plus keyword fallback.",
            ),
            (
                "How are account and card numbers extracted?",
                "Regex and rules in utils/entity_extraction.py—e.g. after 'for account', 'below account', card patterns; LLM entities are aligned to email text only.",
            ),
            (
                "How do you prevent hallucinated account numbers?",
                "align_request_entities() strips any LLM entity not literally present in the customer email body.",
            ),
            (
                "Why template-first for card and statement?",
                "So transaction lists and statement URLs always come from API/DB, never from LLM invention.",
            ),
            (
                "Can the LLM invent a balance?",
                "No for production safety—amounts come from PostgreSQL via mock APIs; templates and filter_api_results_by_validation block unvalidated data.",
            ),
        ],
    ),
    (
        "Validation, APIs & Data",
        [
            (
                "What happens in the validation agent?",
                "It calls POST /validate/account and /validate/card before any balance or transaction API runs.",
            ),
            (
                "Which banking APIs exist?",
                "Validate account, validate card, balance, card transactions, statement—plus health; spec in docs/03_API_SPECIFICATION.md.",
            ),
            (
                "When is the card transactions API skipped?",
                "When card validation fails—Scenario 5 still returns balance but shows a clear invalid-card message, no fake transactions.",
            ),
            (
                "Explain partial failure (Scenario 5).",
                "Valid account 1234567890 gets balance from DB; invalid card 999999999 skips transactions API and gets an error paragraph in the same reply.",
            ),
            (
                "Where do amounts and customer names come from?",
                "Only from database/repository.py via mock_banking.py API responses—never hardcoded in response_builder for demo accounts.",
            ),
            (
                "How is masking done?",
                "utils/masking.py shows last four digits—e.g. account XXXX7890, card XXXX8901—in customer-facing text.",
            ),
            (
                "What is in seed data?",
                "John Doe (1234567890), Jane Smith (9876543210), cards, five transactions for 4567XXXX8901, April 2026 statements—database/seed_data.sql.",
            ),
            (
                "How are statements linked to customers?",
                "statements → accounts → customers join in repository.py so replies include name and download reference.",
            ),
        ],
    ),
    (
        "Gmail & Operations",
        [
            (
                "How do you read and send Gmail?",
                "IMAP via utils/gmail_reader.py for unread mail; SMTP via utils/gmail_sender.py when running main.py --gmail --send.",
            ),
            (
                "What is a Gmail App Password?",
                "A 16-character Google token for IMAP/SMTP when 2FA is on—normal Gmail password is not used in code.",
            ),
            (
                "What does allowed_senders do?",
                "Filters which senders are processed in Gmail mode; empty list in settings.yaml processes all senders.",
            ),
            (
                "How do you avoid duplicate processing?",
                "v1 processes unread per run; production would use message_id deduplication and idempotent audit records.",
            ),
            (
                "What do main.py flags do?",
                "--scenario runs one sample; --text custom body; --gmail reads inbox; --send replies; --mark-read marks processed; --live uses HTTP APIs.",
            ),
        ],
    ),
    (
        "Security, Audit & Compliance",
        [
            (
                "How is PII handled?",
                "Masking in replies, fictional seed names, secrets only in .env, and no real customer data in the repo.",
            ),
            (
                "Why not commit .env?",
                "It holds DATABASE_URL, Gmail App Password, and API secrets—must stay local or in a secret manager.",
            ),
            (
                "What is audit.log vs app.log?",
                "audit.log is JSON per email (intents, API outcomes) from the audit agent; app.log is general application debugging.",
            ),
            (
                "What API security is missing?",
                "No JWT/API keys on mock endpoints—production would add OAuth2, mTLS, or API gateway auth.",
            ),
            (
                "Key assumptions?",
                "Mock core banking, English emails, one email per run, Ollama optional, template-first for money-related reply sections.",
            ),
        ],
    ),
    (
        "Five Business Scenarios & Demo",
        [
            (
                "Scenario 1 — Balance?",
                "Account 1234567890 → John Doe, INR 1,25,000 from DB: python main.py --scenario scenario_1_balance.",
            ),
            (
                "Scenario 2 — Card?",
                "Card 4567XXXX8901 → five transactions listed from PostgreSQL.",
            ),
            (
                "Scenario 3 — Statement?",
                "April 2026 statement including 'below account' line parsing and customer name plus reference URL.",
            ),
            (
                "Scenario 4 — Multi-intent?",
                "One email asks balance and card 987654321—two API calls, one merged reply.",
            ),
            (
                "Scenario 5 — Partial failure?",
                "Valid balance shown; invalid card 999999999 gets validation message without invented transactions.",
            ),
            (
                "Fast pre-interview check?",
                "docker compose up -d postgres && python check_scenarios.py—all five scenarios in under a minute with rules.",
            ),
            (
                "5-minute demo order?",
                "Opening pitch → architecture doc → check_scenarios.py → scenario_4 then scenario_5 → optional Swagger :8000/docs.",
            ),
        ],
    ),
    (
        "Production & Scalability",
        [
            (
                "Is this production-ready?",
                "Architecture is production-style—layers, audit, config—but needs auth, queues, idempotency, and monitoring before real bank load.",
            ),
            (
                "How would you scale email volume?",
                "Queue (SQS/RabbitMQ), worker pool running orchestrator per message, horizontal Postgres read replicas, and rate-limited API client.",
            ),
            (
                "How swap mock for real core banking?",
                "Change BANKING_API_BASE_URL and keep the same REST contract; agents and response_builder unchanged.",
            ),
            (
                "What would you add next?",
                "API authentication, encrypted secrets, idempotent Gmail processing, Prometheus metrics, and stricter LLM output guardrails.",
            ),
            (
                "What is out of scope?",
                "Real CBS, PDF attachments/OCR, RAG policy lookup, fraud scoring, and human-in-the-loop approval UI.",
            ),
        ],
    ),
    (
        "Deep Technical & Gotchas",
        [
            (
                "Why coerce LLM int account numbers to string?",
                "Ollama sometimes returns JSON numbers; Python expects strings for validation APIs—normalize_entity_value fixes Gmail TypeError.",
            ),
            (
                "What is align_request_entities?",
                "Removes LLM-extracted account/card values that do not appear in the original email—anti-hallucination guard.",
            ),
            (
                "What is filter_api_results_by_validation?",
                "Drops API results for entities that failed validation so invalid accounts never show a balance block.",
            ),
            (
                "Why Postgres on port 5433?",
                "Docker maps 5433→5432 to avoid clashing with a local PostgreSQL already on 5432.",
            ),
            (
                "What is apis/factory.py in-process mode?",
                "httpx ASGI transport hits FastAPI inside the same process—CLI works without starting uvicorn.",
            ),
            (
                "Why async httpx in the API client?",
                "API selection agent can call balance and card endpoints concurrently when multi-intent.",
            ),
        ],
    ),
    (
        "Documentation & Deliverables (Section 9)",
        [
            (
                "Where are the five spec documents?",
                "docs/01 through 05—architecture, LLD, API spec, LangGraph workflow, assumptions—indexed in docs/README.md.",
            ),
            (
                "Where is the code for each deliverable?",
                "agents/ + workflows/ (orchestration), apis/mock_banking.py (mock APIs), llm_service.py + prompts/ (LLM), tests/sample_emails.json, logs/ (audit).",
            ),
            (
                "How do you verify the build?",
                "Chain: check_database.py → check_api.py → check_client.py → check_llm.py → check_scenarios.py.",
            ),
        ],
    ),
    (
        "Top Sound Bites (Memorize)",
        [
            (
                "Why LangGraph not one big prompt?",
                "Banking needs deterministic validate-then-fetch steps, auditable nodes, and testable APIs without always calling the LLM.",
            ),
            (
                "Multi-intent in one sentence?",
                "LLM plus rule supplement produce multiple ExtractedRequests; API agent runs both calls; response_builder merges sections.",
            ),
            (
                "Partial failure in one sentence?",
                "Validate first, skip failed APIs, still return success data plus explicit error text in one email—Scenario 5.",
            ),
            (
                "Is the LLM trusted for money?",
                "No—card and statement are template-first; balances trace to PostgreSQL only after successful validation.",
            ),
            (
                "Closing line for the panel?",
                "All Section 9 documentation, development deliverables, and five demo scenarios are implemented with check_scenarios.py as proof.",
            ),
        ],
    ),
]


def add_qa_table(doc: Document, rows: list[tuple[str, str]]) -> None:
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Interview question"
    hdr[1].text = "One-liner answer (say this)"
    for cell in hdr:
        for p in cell.paragraphs:
            for run in p.runs:
                run.bold = True
    for question, answer in rows:
        row = table.add_row().cells
        row[0].text = question
        row[1].text = answer
    doc.add_paragraph()


def build_document() -> Document:
    doc = Document()
    doc.core_properties.title = "Customer Enquiry Automation — Interview Q&A"
    doc.core_properties.subject = "One-liner interview answers"

    title = doc.add_heading("Customer Enquiry Automation", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("Interview Q&A — One-Liner Answers")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if sub.runs:
        sub.runs[0].font.size = Pt(14)
    doc.add_paragraph(f"Generated: {date.today().strftime('%d %B %Y')}")
    doc.add_paragraph(
        "Use this as a quick-reference sheet during technical interviews. "
        "Each answer is one sentence you can speak aloud, then offer to go deeper in code or docs."
    )
    doc.add_paragraph()

    total = sum(len(items) for _, items in QA_SECTIONS)
    doc.add_paragraph(f"Total questions covered: {total}")
    doc.add_paragraph()

    for section_title, items in QA_SECTIONS:
        doc.add_heading(section_title, level=1)
        add_qa_table(doc, items)

    doc.add_heading("Quick commands to mention", level=1)
    for cmd in [
        "python check_scenarios.py — prove all 5 scenarios",
        "python main.py --scenario scenario_4_multi_intent — multi-intent demo",
        "python main.py --scenario scenario_5_partial_failure — partial failure demo",
        "python main.py --gmail --send — live Gmail demo",
        "uvicorn apis.mock_banking:app --port 8000 — Swagger at /docs",
    ]:
        doc.add_paragraph(cmd, style="List Bullet")

    doc.add_heading("Related repository docs", level=1)
    for ref in [
        "docs/INTERVIEW_GUIDE.md — 2-minute pitch",
        "docs/INTERVIEW_EXPECTED_DELIVERABLES.md — Section 9 mapping",
        "docs/04_AGENT_WORKFLOW_LANGGRAPH.md — agent deep dive",
        "docs/05_ASSUMPTIONS_AND_LIMITATIONS.md — honest scope",
    ]:
        doc.add_paragraph(ref, style="List Bullet")

    p = doc.add_paragraph("— End of Q&A document —")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return doc


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = build_document()
    doc.save(OUTPUT)
    print(f"Created: {OUTPUT}")
    print(f"Sections: {len(QA_SECTIONS)}, questions: {sum(len(i) for _, i in QA_SECTIONS)}")


if __name__ == "__main__":
    main()
