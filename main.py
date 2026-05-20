"""
CLI entry — end-to-end agentic email processing (LangGraph).

Usage:
  python main.py                          # run all sample scenarios
  python main.py --scenario scenario_1_balance
  python main.py --live                   # use running uvicorn for APIs
  python main.py --text "Please provide balance for account 1234567890"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from models.schemas import EmailInput
from workflows.orchestrator import AgentOrchestrator

SAMPLES_PATH = Path(__file__).parent / "tests" / "sample_emails.json"


def load_samples() -> dict:
    with open(SAMPLES_PATH, encoding="utf-8") as f:
        return json.load(f)


def run_one(orchestrator: AgentOrchestrator, key: str, sample: dict) -> None:
    print("=" * 70)
    print(sample.get("name", key))
    print("=" * 70)
    email = EmailInput(
        subject=sample.get("subject", ""),
        body=sample["body"],
        sender=sample.get("sender", "customer@example.com"),
    )
    result = orchestrator.process_email(email)
    print("\nIntents:", [i.value for i in result.intents])
    if result.sentiment:
        print(f"Sentiment: {result.sentiment.value}")
    print(f"API calls: {len(result.api_results)} (success: {sum(1 for r in result.api_results if r.success)})")
    print("\n--- Response Email ---\n")
    print(result.response_email)
    print("\n--- Audit trail (last 5) ---")
    for line in result.audit_trail[-5:]:
        print(f"  {line}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Customer enquiry automation (LangGraph)")
    parser.add_argument(
        "--scenario",
        help="Run one sample key from tests/sample_emails.json",
    )
    parser.add_argument(
        "--text",
        help="Process custom email body text",
    )
    parser.add_argument(
        "--subject",
        default="Customer enquiry",
        help="Subject for --text mode",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Call banking APIs via HTTP (uvicorn must be running)",
    )
    args = parser.parse_args()

    orchestrator = AgentOrchestrator(use_live_api=args.live)

    if args.text:
        run_one(
            orchestrator,
            "custom",
            {"name": "Custom email", "body": args.text, "subject": args.subject},
        )
        return

    samples = load_samples()
    if args.scenario:
        if args.scenario not in samples:
            print(f"Unknown scenario: {args.scenario}")
            print("Available:", ", ".join(samples.keys()))
            sys.exit(1)
        run_one(orchestrator, args.scenario, samples[args.scenario])
        return

    for key, sample in samples.items():
        run_one(orchestrator, key, sample)

    print("All scenarios completed.")


if __name__ == "__main__":
    main()
