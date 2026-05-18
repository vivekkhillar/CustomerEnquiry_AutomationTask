# Customer Enquiry Automation System

AI-powered intelligent banking email automation using **Python**, **FastAPI**, **LLaMA 3 (Ollama)**, and **agentic AI (LangGraph)**.

Automatically processes customer emails for balance enquiries, credit card usage, statement requests, and multi-intent emails—with validation, API orchestration, and professional response generation.

## Features

- Email preprocessing and understanding
- Multi-intent detection (balance, card, statement)
- Sentiment analysis (neutral, positive, negative, urgent)
- Entity extraction (account, card, period, transaction count)
- Mock core banking APIs (validate, balance, transactions, statement)
- Partial success handling (Scenario 5)
- Audit logging and sensitive data masking
- LLM responses via Ollama; **rule-based fallback** when LLM is offline

## Project Structure

```
├── agents/           # Agent implementations
├── apis/             # Mock FastAPI banking APIs + HTTP client
├── config/           # settings.yaml
├── docs/             # Architecture & API docs
├── logs/             # Added .gitkeep which will keep the logs
├── models/           # Pydantic schemas
├── prompts/          # LLM prompt templates
├── workflows/        # LangGraph orchestrator + LLM service
├── utils/            # Config, logging, masking
├── tests/            # Pytest + sample emails
├── main.py           # CLI entry point
└── requirements.txt
```

## Quick Start

### 1. Install dependencies

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start mock banking APIs

```bash
uvicorn apis.mock_banking:app --reload --port 8000
```

### 3. (Optional) Start Ollama with LLaMA 3

```bash
ollama pull llama3
ollama serve
```

Without Ollama, the system uses rule-based NLP (works for all sample scenarios).

### 4. Run automation

```bash
# All 5 sample scenarios
python main.py

# Single scenario
python main.py --scenario scenario_5

# Custom email
python main.py --body "Please send balance for account 1234567890"
```

### 5. Run tests

```bash
pytest tests/ -v
```

## Docker

```bash
docker compose up --build
```

API available at http://localhost:8000/docs

## Sample Scenarios

| ID | Description |
|----|-------------|
| scenario_1 | Account balance enquiry |
| scenario_2 | Credit card transactions |
| scenario_3 | Bank statement request |
| scenario_4 | Multiple intents in one email |
| scenario_5 | Partial validation failure |

## Configuration

Copy `.env.example` to `.env` or edit `config/settings.yaml`:

- `OLLAMA_BASE_URL` – Ollama endpoint
- `BANKING_API_BASE_URL` – mock API base URL
- `LLM_MODEL` – default `llama3`

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Specification](docs/API_SPECIFICATION.md)
- [Agent Workflow](docs/AGENT_WORKFLOW.md)

## Technology Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.11+ |
| API Framework | FastAPI |
| LLM | LLaMA 3 via Ollama |
| Agent Framework | LangGraph |
| LLM Integration | LangChain |
| HTTP Client | httpx |

## License

Internal assessment project – mock data only, no real banking integration.
