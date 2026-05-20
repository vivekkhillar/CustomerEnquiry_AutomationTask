"""
Test LangGraph orchestrator (Steps 8–9) — all interview scenarios.

Run:
  docker compose up -d postgres
  python check_orchestrator.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from models.schemas import EmailInput
from workflows.orchestrator import AgentOrchestrator

SAMPLES = Path(__file__).parent / "tests" / "sample_emails.json"


def main() -> None:
    with open(SAMPLES, encoding="utf-8") as f:
        samples = json.load(f)

    orchestrator = AgentOrchestrator(use_live_api=False)
    passed = 0

    print("=" * 60)
    print("LangGraph Orchestrator — End-to-end tests")
    print("=" * 60)
    print(f"LLM available: {orchestrator.llm.llm_available}")
    print()

    for key, sample in samples.items():
        print(f"--- {sample['name']} ({key}) ---")
        email = EmailInput(
            subject=sample.get("subject", ""),
            body=sample["body"],
            sender=sample.get("sender", "customer@example.com"),
        )
        try:
            result = orchestrator.process_email(email)
        except Exception as exc:
            print(f"  FAIL: {exc}")
            continue

        assert result.response_email, "empty response"
        assert "Dear Customer" in result.response_email

        if key == "scenario_1_balance":
            assert any(i.value == "balance_enquiry" for i in result.intents)
            assert any(r.success for r in result.api_results)
        elif key == "scenario_4_multi_intent":
            assert len(result.intents) >= 2
        elif key == "scenario_5_partial_failure":
            assert any(
                v.entity_type == "card" and not v.valid
                for v in result.validation_results
            )
            assert "could not be validated" in result.response_email.lower() or "Credit Card" in result.response_email

        print(f"  intents: {[i.value for i in result.intents]}")
        print(f"  sentiment: {result.sentiment.value if result.sentiment else 'n/a'}")
        print(f"  apis: {sum(1 for r in result.api_results if r.success)}/{len(result.api_results)} ok")
        print(f"  response: {len(result.response_email)} chars")
        print("  OK")
        passed += 1
        print()

    print("=" * 60)
    print(f"Passed {passed}/{len(samples)} scenarios")
    print("=" * 60)
    if passed < len(samples):
        sys.exit(1)


if __name__ == "__main__":
    main()
