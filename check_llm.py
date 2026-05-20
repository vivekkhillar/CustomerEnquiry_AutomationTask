"""
Test LLM service (Step 6) — LangChain + Ollama with rule fallback.

Run:
  python check_llm.py

For real LLM responses (optional):
  ollama pull llama3
  ollama serve
"""

import logging

from utils.config_loader import load_settings
from utils.email_processor import preprocess_email
from workflows.llm_service import LLMService

# Reduce noisy warnings during demo; keep errors visible
logging.basicConfig(level=logging.WARNING, format="%(levelname)s | %(message)s")

SAMPLE_EMAILS = [
    {
        "name": "Scenario 1 — Balance",
        "body": "Please provide my savings account balance for account number 1234567890.",
    },
    {
        "name": "Scenario 4 — Multi-intent",
        "body": (
            "Please share my account balance for account 1234567890 and also send "
            "last 3 transactions of my credit card 987654321."
        ),
    },
    {
        "name": "Scenario 5 — Partial (for later)",
        "body": (
            "Please provide balance for account 1234567890 and card transactions "
            "for card 999999999."
        ),
    },
    {
        "name": "Urgent tone",
        "body": "I need my balance URGENTLY for account 1234567890. This is unacceptable!",
    },
]


# Test LLM service on sample emails: summary, intents, sentiment (Step 6).
def main() -> None:
    settings = load_settings()
    base_url = settings["llm"]["base_url"]
    server_up = LLMService.check_ollama_server(base_url)

    llm = LLMService(settings)

    print("=" * 60)
    print("Step 6 — LLM Service (LangChain)")
    print("=" * 60)
    print(f"Model:         {llm.model}")
    print(f"Ollama URL:    {base_url}")
    print(f"Ollama server: {'RUNNING' if server_up else 'NOT RUNNING'}")
    print(
        f"LLM mode:      "
        f"{'LangChain + Ollama' if llm.llm_available else 'Rule-based fallback'}"
    )
    print(f"Fallback:      {llm.fallback_to_rules}")
    print()

    if not server_up:
        print("Note: Ollama is not started — results below use rule-based NLP.")
        print("      This is expected and still passes Step 6.")
        print()
        print("  Option A — Ollama via Docker (recommended on Windows):")
        print("    docker compose up -d ollama")
        print("    docker exec banking_ollama ollama pull llama3")
        print("    python check_llm.py")
        print("    (or run: .\\scripts\\setup_ollama_docker.ps1)")
        print()
        print("  Option B — Native install: https://ollama.com then ollama serve")
        print()

    for sample in SAMPLE_EMAILS:
        print("-" * 60)
        print(sample["name"])
        print("-" * 60)
        cleaned, _ = preprocess_email("", sample["body"])

        understanding = llm.understand_email("", sample["body"], cleaned)
        print("\nSummary:", understanding.summary)

        requests, intent_summary = llm.classify_intents(cleaned)
        source = "LLM" if llm.llm_available else "rules"
        print(f"\nIntents ({source}):")
        for r in requests:
            print(
                f"  - {r.intent.value} | account={r.account_number} "
                f"| card={r.card_number} | period={r.statement_period} "
                f"| tx_count={r.transaction_count}"
            )
        if intent_summary and llm.llm_available:
            print(f"  LLM summary: {intent_summary}")

        sentiment = llm.analyze_sentiment(cleaned)
        print(
            f"\nSentiment ({source}): {sentiment.sentiment.value} | "
            f"escalation={sentiment.is_escalation} | {sentiment.reasoning}"
        )

    print("\n" + "=" * 60)
    print("Step 6 LLM check OK")
    print("=" * 60)


if __name__ == "__main__":
    main()
