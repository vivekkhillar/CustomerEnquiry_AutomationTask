"""
Verify interview business scenarios 1–5 (rules-based, fast, no Ollama required).

Run: docker compose up -d postgres && python check_scenarios.py
"""

from __future__ import annotations

import sys

from models.schemas import EmailInput, ExtractedRequest, IntentType
from utils.config_loader import load_settings
from utils.entity_extraction import align_request_entities, normalize_entity_value
from workflows.llm_service import LLMService
from workflows.orchestrator import AgentOrchestrator


def _orchestrator_rules_only() -> AgentOrchestrator:
    settings = load_settings()
    settings["llm"]["base_url"] = "http://127.0.0.1:1"
    settings["llm"]["fallback_to_rules"] = True
    return AgentOrchestrator(settings, use_live_api=False)


def assert_contains(text: str, *parts: str) -> None:
    lower = text.lower()
    for part in parts:
        if part.lower() not in lower:
            raise AssertionError(f"Expected {part!r} in response:\n{text}")


def assert_not_contains(text: str, *parts: str) -> None:
    lower = text.lower()
    for part in parts:
        if part.lower() in lower:
            raise AssertionError(f"Did not expect {part!r} in response:\n{text}")


def test_llm_int_account_number() -> None:
    text = "balance for account 1234567890"
    acct, card = align_request_entities(
        "balance_enquiry", 1234567890, None, text
    )
    assert acct == "1234567890", (acct, card)
    assert normalize_entity_value(1234567890) == "1234567890"
    llm = LLMService(
        {"llm": {"fallback_to_rules": True, "provider": "ollama", "base_url": "http://127.0.0.1:1"}}
    )
    parsed = llm._parse_intents(
        [
            {
                "intent": "balance_enquiry",
                "account_number": 1234567890,
                "card_number": None,
                "transaction_count": 5,
                "confidence": 0.9,
            }
        ],
        text,
    )
    assert parsed[0].account_number == "1234567890"
    print("  OK LLM int account_number coerced to string")


def test_entity_hallucination_blocked() -> None:
    llm = LLMService({"llm": {"fallback_to_rules": True, "provider": "ollama", "base_url": "http://127.0.0.1:1"}})
    text = "please send account details for 12345"
    raw = [
        {
            "intent": "balance_enquiry",
            "account_number": "1234567890",
            "card_number": None,
            "transaction_count": 5,
            "confidence": 0.9,
        }
    ]
    parsed = llm._parse_intents(raw, text)
    assert parsed[0].account_number == "12345", parsed[0].account_number
    print("  OK LLM hallucination stripped")


def test_invalid_account_only() -> None:
    orch = _orchestrator_rules_only()
    body = "please send account details for 12345"
    email = EmailInput(subject="Account details", body=body, sender="test@example.com")
    result = orch.process_email(email)

    assert IntentType.BALANCE_INQUIRY in result.intents, result.intents
    assert_not_contains(result.response_email, "1,25,000", "125,000")
    assert_contains(result.response_email, "not registered with our bank")
    assert_not_contains(
        result.response_email,
        "1,25,000",
        "credit card",
        "could not be validated",
    )
    print("  OK invalid account 12345")


def test_scenario_1() -> None:
    orch = _orchestrator_rules_only()
    email = EmailInput(
        body="Please provide my savings account balance for account number 1234567890."
    )
    result = orch.process_email(email)
    assert IntentType.BALANCE_INQUIRY in result.intents
    assert any(r.success for r in result.api_results)
    assert_contains(result.response_email, "1,25,000", "XXXX7890", "John Doe")
    print("  OK scenario 1 balance (dynamic from DB)")


def test_scenario_2() -> None:
    orch = _orchestrator_rules_only()
    email = EmailInput(
        subject="Card transaction history",
        body="Please share my last 5 credit card transactions for card 4567XXXX8901.",
    )
    result = orch.process_email(email)
    assert IntentType.CARD_USAGE in result.intents
    tx_result = next(
        (r for r in result.api_results if r.success and r.data and "transactions" in r.data),
        None,
    )
    assert tx_result is not None, "Expected card transactions API success"
    assert len(tx_result.data["transactions"]) == 5, tx_result.data
    assert_contains(
        result.response_email,
        "We have processed your request successfully.",
        "Credit Card Transactions",
        "Amazon",
        "Flipkart",
        "Swiggy",
        "Uber",
        "DMart",
        "XXXXXXXX8901",
    )
    # Opening line must appear before transaction details
    success_idx = result.response_email.find("We have processed your request successfully.")
    tx_idx = result.response_email.find("Credit Card Transactions")
    assert success_idx < tx_idx, "Opening line should precede transaction block"
    print("  OK scenario 2 card (5 transactions from DB)")


def test_llm_single_intent_supplemented() -> None:
    body = (
        "Please share my account balance for account 1234567890 and also send "
        "last 3 transactions of my credit card 987654321."
    )
    llm = LLMService(
        {"llm": {"fallback_to_rules": True, "provider": "ollama", "base_url": "http://127.0.0.1:1"}}
    )
    only_balance = llm._parse_intents(
        [
            {
                "intent": "balance_enquiry",
                "account_number": 1234567890,
                "card_number": None,
                "transaction_count": 5,
                "confidence": 0.9,
            }
        ],
        body,
    )
    merged = llm._ensure_multi_intents(only_balance, body)
    intents = [r.intent for r in merged]
    assert IntentType.BALANCE_INQUIRY in intents
    assert IntentType.CARD_USAGE in intents, intents
    card_req = next(r for r in merged if r.intent == IntentType.CARD_USAGE)
    assert card_req.card_number == "987654321"
    assert card_req.transaction_count == 3
    print("  OK LLM single intent supplemented with card_usage")


def test_single_balance_send_phrase() -> None:
    body = "Please send the account balance for 1234567890"
    llm = LLMService(
        {"llm": {"fallback_to_rules": True, "provider": "ollama", "base_url": "http://127.0.0.1:1"}}
    )
    requests = llm._rule_based_intents(body)
    assert len(requests) == 1, [r.intent.value for r in requests]
    assert requests[0].intent == IntentType.BALANCE_INQUIRY
    assert requests[0].account_number == "1234567890"
    # Simulate LLM returning balance + spurious statement
    parsed = llm._parse_intents(
        [
            {"intent": "balance_enquiry", "account_number": "1234567890", "confidence": 0.9},
            {"intent": "statement_request", "account_number": "1234567890", "confidence": 0.8},
        ],
        body,
    )
    reconciled = llm._reconcile_with_rules(llm._deduplicate_intents(parsed), body)
    assert len(reconciled) == 1, [r.intent.value for r in reconciled]
    assert reconciled[0].intent == IntentType.BALANCE_INQUIRY
    print("  OK single balance ('please send account balance')")


def test_deduplicate_duplicate_intents() -> None:
    llm = LLMService(
        {"llm": {"fallback_to_rules": True, "provider": "ollama", "base_url": "http://127.0.0.1:1"}}
    )
    dupes = [
        ExtractedRequest(intent=IntentType.BALANCE_INQUIRY, account_number="1234567890", confidence=0.9),
        ExtractedRequest(intent=IntentType.BALANCE_INQUIRY, account_number="1234567890", confidence=0.85),
    ]
    merged = llm._deduplicate_intents(dupes)
    assert len(merged) == 1
    assert merged[0].intent == IntentType.BALANCE_INQUIRY
    print("  OK deduplicate duplicate balance_enquiry")


def test_scenario_4_multi_intent() -> None:
    orch = _orchestrator_rules_only()
    body = (
        "Please share my account balance for account 1234567890 and also send "
        "last 3 transactions of my credit card 987654321."
    )
    email = EmailInput(
        subject="Balance and card transactions",
        body=body,
    )
    result = orch.process_email(email)
    assert IntentType.BALANCE_INQUIRY in result.intents, result.intents
    assert IntentType.CARD_USAGE in result.intents, result.intents
    assert len(result.intents) >= 2, result.intents
    balance_ok = any(
        r.success and r.data and "available_balance" in r.data for r in result.api_results
    )
    card_ok = any(
        r.success and r.data and "transactions" in r.data for r in result.api_results
    )
    assert balance_ok and card_ok, result.api_results
    assert_contains(
        result.response_email,
        "Account Balance",
        "Credit Card Transactions",
        "1,25,000",
        "XXXXX4321",
        "Jane Smith",
        "Flipkart",
    )
    print("  OK scenario 4 multi-intent (balance + card)")


def test_scenario_3() -> None:
    orch = _orchestrator_rules_only()
    body = (
        "Kindly send my bank statement for April 2026 for below account\n"
        "1234567890"
    )
    email = EmailInput(subject="Bank statement", body=body)
    result = orch.process_email(email)
    assert IntentType.STATEMENT_REQUEST in result.intents
    stmt = next(
        (r for r in result.api_results if r.success and r.data and "reference" in r.data),
        None,
    )
    assert stmt is not None, result.api_results
    assert stmt.data.get("customer_name") == "John Doe"
    assert stmt.data.get("account_number") == "1234567890"
    assert_contains(
        result.response_email,
        "We have processed your request successfully.",
        "Bank Statement",
        "John Doe",
        "April 2026",
        "STMT-APR-2026-1234567890",
        "bank.example/statements",
        "XXXX7890",
    )
    print("  OK scenario 3 statement (customer mapped from DB)")


def test_account_card_not_swapped() -> None:
    from utils.entity_extraction import extract_account_numbers, extract_card_numbers

    body = (
        "Please provide balance for account 112234567890 and "
        "card transactions for card 9999999999"
    )
    accounts = extract_account_numbers(body)
    cards = extract_card_numbers(body, accounts)
    assert "112234567890" in accounts, accounts
    assert "9999999999" in cards, cards
    assert "9999999999" not in accounts, accounts
    assert "112234567890" not in cards, cards

    orch = _orchestrator_rules_only()
    result = orch.process_email(EmailInput(body=body))
    assert IntentType.BALANCE_INQUIRY in result.intents
    assert IntentType.CARD_USAGE in result.intents
    assert_contains(result.response_email, "7890", "9999")
    assert "not registered" in result.response_email.lower()
    assert "could not be validated" in result.response_email.lower()
    # Account line must end with 7890, not card's 9999
    acct_line = next(
        l for l in result.response_email.splitlines() if "account number" in l.lower()
    )
    assert "7890" in acct_line and "9999" not in acct_line, acct_line
    print("  OK account/card entities not swapped (1122...7890 vs 9999...9999)")


def test_scenario_5() -> None:
    orch = _orchestrator_rules_only()
    email = EmailInput(
        body=(
            "Please provide balance for account 1234567890 and "
            "card transactions for card 999999999."
        )
    )
    result = orch.process_email(email)
    assert_contains(result.response_email, "1,25,000", "could not be validated")
    print("  OK scenario 5 partial failure")


def main() -> None:
    print("=" * 60)
    print("Business scenario checks (rule-based)")
    print("=" * 60)
    try:
        test_llm_int_account_number()
        test_entity_hallucination_blocked()
        test_invalid_account_only()
        test_scenario_1()
        test_scenario_2()
        test_scenario_3()
        test_llm_single_intent_supplemented()
        test_single_balance_send_phrase()
        test_deduplicate_duplicate_intents()
        test_scenario_4_multi_intent()
        test_account_card_not_swapped()
        test_scenario_5()
    except Exception as exc:
        print(f"FAIL: {exc}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    print("=" * 60)
    print("All scenario checks passed")
    print("=" * 60)


if __name__ == "__main__":
    main()
