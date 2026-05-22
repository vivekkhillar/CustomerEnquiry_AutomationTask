"""
Generate interview submission DOCX: high-level execution flow.

Run: pip install python-docx && python scripts/generate_interview_execution_docx.py
Output: docs/CustomerEnquiry_Execution_Flow_Interview.docx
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
OUTPUT = ROOT / "docs" / "CustomerEnquiry_Execution_Flow_Interview.docx"


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def add_para(doc: Document, text: str, bold: bool = False) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    p.paragraph_format.space_after = Pt(6)


def add_bullet(doc: Document, text: str) -> None:
    doc.add_paragraph(text, style="List Bullet")


def add_numbered(doc: Document, text: str) -> None:
    doc.add_paragraph(text, style="List Number")


def build_document() -> Document:
    doc = Document()
    doc.core_properties.title = "Customer Enquiry Automation — Execution Flow"
    doc.core_properties.subject = "Interview submission — high-level process"

    # Title
    title = doc.add_heading("Customer Enquiry Automation System", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("High-Level Execution Flow & Interview Guide")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].font.size = Pt(14)
    doc.add_paragraph(f"Document date: {date.today().strftime('%d %B %Y')}")
    doc.add_paragraph("Classification: Internal — Assessment Project")
    doc.add_paragraph()

    add_heading(doc, "1. Executive Summary", 1)
    add_para(
        doc,
        "This project is an AI-powered banking email automation system. It reads customer "
        "emails (Gmail or sample text), understands intent and sentiment using LLaMA 3 "
        "(Ollama) with LangChain, validates account and card numbers, calls mock core "
        "banking REST APIs backed by PostgreSQL, and generates professional reply emails. "
        "It supports multi-intent emails and partial validation failures (e.g. valid balance "
        "plus invalid card) in a single response.",
    )

    add_heading(doc, "2. Technology Stack", 1)
    for item in [
        "Python 3.11+ — application language",
        "LangGraph — seven-agent orchestration pipeline",
        "LangChain + Ollama (LLaMA 3) — NLP with rule-based fallback",
        "FastAPI — mock core banking REST APIs",
        "PostgreSQL (Docker) — customer, account, card, statement data",
        "Gmail IMAP/SMTP — optional production-style email in/out",
        "Pydantic — typed data models between pipeline steps",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "3. High-Level Architecture", 1)
    add_para(doc, "Layers (top to bottom):", bold=True)
    flow = """
Customer Email (Gmail IMAP or sample JSON)
        ↓
main.py — entry point
        ↓
AgentOrchestrator (LangGraph) — 7 agents in sequence
        ↓
LLM Service (intent, sentiment, summary) — optional Ollama
        ↓
Banking API Client (HTTP or in-process)
        ↓
Mock Banking APIs (FastAPI — apis/mock_banking.py)
        ↓
Database Repository (database/repository.py)
        ↓
PostgreSQL (Docker port 5433)
        ↓
Response Email (template + DB data) → optional Gmail SMTP reply
"""
    p = doc.add_paragraph(flow)
    p.style = "No Spacing"
    for run in p.runs:
        run.font.name = "Consolas"
        run.font.size = Pt(9)

    add_para(
        doc,
        "Important: Agents never access the database directly. They only call banking APIs; "
        "APIs use the repository layer to read PostgreSQL.",
    )

    add_heading(doc, "4. End-to-End Execution Flow (7 Agents)", 1)
    agents = [
        ("Agent 1 — Email Understanding", "Preprocess email text; optional LLM summary.", "agents/email_understanding.py"),
        ("Agent 2 — Intent Classification", "Detect balance / card / statement intents; extract account & card numbers.", "agents/intent_classification.py + workflows/llm_service.py"),
        ("Agent 3 — Sentiment Analysis", "Classify neutral, positive, negative, or urgent.", "agents/sentiment.py"),
        ("Agent 4 — Validation", "Call validate account/card APIs; check numbers exist in DB.", "agents/validation.py"),
        ("Agent 5 — API Selection", "Call balance, card transactions, or statement APIs.", "agents/api_selection.py"),
        ("Agent 6 — Response Generation", "Build professional reply from API results (template-first).", "agents/response_generation.py + utils/response_builder.py"),
        ("Agent 7 — Audit Logging", "Write JSON audit record to logs/audit.log.", "agents/audit.py"),
    ]
    for i, (name, desc, path) in enumerate(agents, 1):
        add_numbered(doc, f"{name}: {desc}")
        add_bullet(doc, f"Code: {path}")

    add_heading(doc, "5. LLM → Mock API → Database → Response", 1)
    add_para(doc, "The LLM does not call banking APIs directly. Flow:", bold=True)
    steps = [
        "LLM classifies email → produces list of intents (e.g. balance_enquiry + card_usage).",
        "Validation Agent calls POST /api/v1/validate/account and /validate/card.",
        "API Selection Agent calls balance, transactions, or statement endpoints as needed.",
        "Each FastAPI route calls database/repository.py (SQL on PostgreSQL).",
        "API returns JSON (balance, transactions, statement reference, customer name).",
        "Response Agent formats 'Dear Customer…' email using that JSON (masked account/card).",
    ]
    for s in steps:
        add_numbered(doc, s)

    add_heading(doc, "6. How to Execute — Step-by-Step Setup", 1)

    add_heading(doc, "6.1 One-Time Setup", 2)
    setup_cmds = [
        'cd "CustomerEnquiry_AutomationTask"',
        "python -m venv venv",
        r".\venv\Scripts\Activate.ps1",
        "pip install -r requirements.txt",
        "copy .env.example .env",
        "(Edit .env: DATABASE_URL, optional Gmail and Ollama URLs)",
    ]
    for c in setup_cmds:
        add_bullet(doc, c)

    add_heading(doc, "6.2 Start Infrastructure", 2)
    add_bullet(doc, "docker compose up -d postgres")
    add_bullet(doc, "docker compose up -d ollama  (optional, for LLM)")
    add_bullet(doc, "docker exec banking_ollama ollama pull llama3  (first time only)")
    add_bullet(doc, "python check_database.py  (verify DB seed data)")

    add_heading(doc, "6.3 Run Full Pipeline (Recommended — No Separate API Server)", 2)
    add_para(
        doc,
        "main.py uses in-process FastAPI: APIs still hit PostgreSQL; uvicorn not required.",
    )
    run_cmds = [
        "python check_scenarios.py          — fast test of all 5 business scenarios",
        "python main.py                     — all sample emails",
        "python main.py --scenario scenario_1_balance",
        "python main.py --scenario scenario_4_multi_intent",
        "python main.py --gmail --send      — Gmail unread → process → SMTP reply",
    ]
    for c in run_cmds:
        add_bullet(doc, c)

    add_heading(doc, "6.4 Run with Live API Server (Optional — Swagger Demo)", 2)
    add_para(doc, "Terminal 1: docker compose up -d postgres")
    add_para(doc, "Terminal 2: uvicorn apis.mock_banking:app --reload --port 8000")
    add_para(doc, "Browser: http://127.0.0.1:8000/docs")
    add_para(doc, "Terminal 3: python main.py --scenario scenario_1_balance --live")

    add_heading(doc, "7. Five Business Scenarios", 1)
    scenarios = [
        ("Scenario 1 — Balance", "Account 1234567890 → balance INR 1,25,000 (John Doe).", "scenario_1_balance"),
        ("Scenario 2 — Card transactions", "Card 4567XXXX8901 → last 5 transactions from DB.", "scenario_2_card"),
        ("Scenario 3 — Statement", "April 2026 statement for account (incl. below account line).", "scenario_3_statement"),
        ("Scenario 4 — Multi-intent", "Balance + card 987654321 (3 transactions) in one email.", "scenario_4_multi_intent"),
        ("Scenario 5 — Partial failure", "Valid balance + invalid card 999999999.", "scenario_5_partial_failure"),
    ]
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Scenario"
    hdr[1].text = "Description"
    hdr[2].text = "Run command key"
    for name, desc, key in scenarios:
        row = table.add_row().cells
        row[0].text = name
        row[1].text = desc
        row[2].text = f"python main.py --scenario {key}"
    doc.add_paragraph()

    add_heading(doc, "8. Interview Demonstration Checklist", 1)
    demo = [
        "End-to-end workflow — python main.py or --gmail --send",
        "Multi-intent handling — scenario_4_multi_intent",
        "Partial validation failure — scenario_5_partial_failure",
        "Response generation — masked account/card, DB amounts, professional tone",
        "API orchestration — check_api.py or Swagger + validate → balance flow",
    ]
    for d in demo:
        add_bullet(doc, d)

    add_heading(doc, "9. Expected Deliverables Mapping (Section 9)", 1)
    add_heading(doc, "Documentation", 2)
    docs = [
        ("Solution architecture", "docs/01_SOLUTION_ARCHITECTURE.md"),
        ("Low-level design", "docs/02_LOW_LEVEL_DESIGN.md"),
        ("API specifications", "docs/03_API_SPECIFICATION.md"),
        ("Agent workflow (LangGraph)", "docs/04_AGENT_WORKFLOW_LANGGRAPH.md"),
        ("Assumptions and limitations", "docs/05_ASSUMPTIONS_AND_LIMITATIONS.md"),
    ]
    for name, path in docs:
        add_bullet(doc, f"{name} → {path}")

    add_heading(doc, "Development deliverables", 2)
    dev = [
        ("Python source code", "agents/, workflows/, apis/, database/, utils/, models/"),
        ("Mock APIs", "apis/mock_banking.py"),
        ("LLM integration", "workflows/llm_service.py, prompts/"),
        ("Agent orchestration", "workflows/orchestrator.py"),
        ("Sample test emails", "tests/sample_emails.json"),
        ("Logging framework", "utils/logging_config.py, logs/"),
        ("Configuration", "config/settings.yaml, .env.example"),
        ("README", "README.md"),
    ]
    for name, path in dev:
        add_bullet(doc, f"{name} → {path}")

    add_heading(doc, "10. Key Configuration", 1)
    add_bullet(doc, "DATABASE_URL=postgresql://banking_user:banking_pass@127.0.0.1:5433/banking_db")
    add_bullet(doc, "BANKING_API_BASE_URL=http://127.0.0.1:8000")
    add_bullet(doc, "OLLAMA_BASE_URL=http://localhost:11434")
    add_bullet(doc, "Gmail: GMAIL_ADDRESS, GMAIL_APP_PASSWORD, allowed_senders in settings.yaml")

    add_heading(doc, "11. Seed Test Data (PostgreSQL)", 1)
    add_bullet(doc, "Valid accounts: 1234567890 (John Doe), 9876543210 (Jane Smith)")
    add_bullet(doc, "Valid cards: 4567XXXX8901, 987654321 (Jane)")
    add_bullet(doc, "Invalid for demos: account 12345, card 999999999")
    add_bullet(doc, "Statement: April 2026 for seeded accounts")

    add_heading(doc, "12. Assumptions (Summary)", 1)
    for a in [
        "Core banking is mocked via FastAPI + PostgreSQL, not a live CBS.",
        "LLM uses local Ollama with rule-based fallback when offline.",
        "Replies for card/statement use templates; balances come from API/DB only.",
        "English emails; one email processed per run.",
    ]:
        add_bullet(doc, a)

    add_heading(doc, "13. Repository Documentation Index", 1)
    add_bullet(doc, "Full technical guide: docs/PROJECT_COMPLETE_GUIDE.md")
    add_bullet(doc, "Interview deliverables script: docs/INTERVIEW_EXPECTED_DELIVERABLES.md")
    add_bullet(doc, "Live demo script: docs/07_DEMONSTRATION_GUIDE.md")
    add_bullet(doc, "Build progress: PROGRESS.md")

    doc.add_paragraph()
    p = doc.add_paragraph("— End of document —")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    return doc


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = build_document()
    doc.save(OUTPUT)
    print(f"Created: {OUTPUT}")


if __name__ == "__main__":
    main()
