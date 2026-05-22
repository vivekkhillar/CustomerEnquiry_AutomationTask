# Interview Documentation Index

Use these documents to explain the **Customer Enquiry Automation** project to interviewers.  
They map directly to **Section 9 — Expected Deliverables**.

**Project build status (May 2026):** Steps **1–10 complete** — end-to-end LangGraph pipeline, Gmail, DB-driven responses, multi-intent, scenario tests. See [../PROGRESS.md](../PROGRESS.md).

| Document | Deliverable | Purpose | Status |
|----------|-------------|---------|--------|
| **[CustomerEnquiry_Execution_Flow_Interview.docx](CustomerEnquiry_Execution_Flow_Interview.docx)** | **Interview submission (Word)** | **High-level execution flow — print/submit** | ✅ |
| **[INTERVIEW_EXPECTED_DELIVERABLES.md](INTERVIEW_EXPECTED_DELIVERABLES.md)** | **Section 9 + demo script** | **How to explain every required deliverable to interviewers** | ✅ New |
| [01_SOLUTION_ARCHITECTURE.md](01_SOLUTION_ARCHITECTURE.md) | Solution architecture | High-level system design, layers, tech stack | ✅ Updated |
| [02_LOW_LEVEL_DESIGN.md](02_LOW_LEVEL_DESIGN.md) | Low-level design | Modules, classes, data flow, DB schema | ✅ Updated |
| [03_API_SPECIFICATION.md](03_API_SPECIFICATION.md) | API specifications | Mock banking REST contracts | ✅ Implemented |
| [04_AGENT_WORKFLOW_LANGGRAPH.md](04_AGENT_WORKFLOW_LANGGRAPH.md) | Agent workflow | **LangGraph** orchestration, all 7 agents | ✅ Implemented |
| [05_ASSUMPTIONS_AND_LIMITATIONS.md](05_ASSUMPTIONS_AND_LIMITATIONS.md) | Assumptions & limitations | Scope, security, what is mocked | ✅ Updated |
| [06_DEVELOPMENT_DELIVERABLES.md](06_DEVELOPMENT_DELIVERABLES.md) | Development deliverables | Code inventory, config, logging, tests | ✅ Updated |
| [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md) | Demonstration | How to demo scenarios live | ✅ Updated |
| [OLLAMA_DOCKER.md](OLLAMA_DOCKER.md) | Ollama in Docker | LLaMA without native Ollama install | ✅ Complete |
| [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md) | Quick pitch | 2–3 minute opening narrative | ✅ Updated |
| **[PROJECT_COMPLETE_GUIDE.md](PROJECT_COMPLETE_GUIDE.md)** | **Full walkthrough** | **Every flow, function order, easy language** | ✅ New |

**Quick reference for daily build status:** [../PROGRESS.md](../PROGRESS.md)

**New to the codebase?** Start here → **[PROJECT_COMPLETE_GUIDE.md](PROJECT_COMPLETE_GUIDE.md)**

**One-page interview pitch:** [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md)

**Fast verification (no Ollama required):** `python check_scenarios.py`

**Full pipeline:** `python main.py` or `python main.py --gmail --send`
