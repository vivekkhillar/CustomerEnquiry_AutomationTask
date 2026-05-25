"""
CLI entry point — Customer Enquiry Automation (LangGraph).

Usage:
  # Sample scenarios (no Gmail)
  python main.py
  python main.py --scenario scenario_1_balance
  python main.py --text "Please provide balance for account 1234567890"

  # Gmail: unread → agents → reply (production-style)
  python main.py --gmail
  python main.py --gmail --send
  python main.py --gmail --send --mark-read

  # Banking APIs via running uvicorn
  python main.py --gmail --send --live
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from models.schemas import EmailInput
from utils.config_loader import load_settings
from utils.gmail_pipeline import run_gmail_inbox
from utils.logging_config import setup_logging
from workflows.orchestrator import AgentOrchestrator

SAMPLES_PATH = Path(__file__).parent / "tests" / "sample_emails.json"


def load_samples() -> dict:
    with open(SAMPLES_PATH, encoding="utf-8") as f:
        return json.load(f)

# Not required fall back from main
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
    print(
        f"API calls: {len(result.api_results)} "
        f"(success: {sum(1 for r in result.api_results if r.success)})"
    )
    print("\n--- Response Email ---\n")
    print(result.response_email)
    print("\n--- Audit trail (last 5) ---")
    for line in result.audit_trail[-5:]:
        print(f"  {line}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Customer enquiry automation — LangGraph + Gmail + banking APIs"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--gmail",
        action="store_true",
        help="Process UNREAD Gmail (IMAP) instead of sample JSON",
    )
    mode.add_argument(
        "--scenario",
        help="Run one sample from tests/sample_emails.json",
    )
    mode.add_argument(
        "--text",
        help="Process custom email body text",
    )
    parser.add_argument(
        "--subject",
        default="Customer enquiry",
        help="Subject for --text mode",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="With --gmail: SMTP reply to original sender",
    )
    parser.add_argument(
        "--mark-read",
        action="store_true",
        help="With --gmail --send: mark processed mail as read",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Use running uvicorn for banking APIs (http://127.0.0.1:8000)",
    )
    args = parser.parse_args()

    settings = load_settings()
    setup_logging(settings["logging"]["log_dir"], settings["logging"]["level"])
    orchestrator = AgentOrchestrator(settings, use_live_api=args.live)

    if args.gmail:
        run_gmail_inbox(
            orchestrator,
            settings,
            send_reply=args.send,
            mark_read=args.mark_read,
        )
        return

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
