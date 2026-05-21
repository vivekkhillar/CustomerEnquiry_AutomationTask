"""
Build customer response emails matching interview spec format (Section 12).

Used by Response Generation Agent (Step 8) when LLM is unavailable or as structured base.
"""

from __future__ import annotations

import re
from typing import Any

from models.schemas import APIExecutionResult, ExtractedRequest, IntentType, SentimentType, ValidationResult
from utils.entity_extraction import extract_card_numbers, extract_account_numbers
from utils.masking import mask_account, mask_card


# Strip LLM meta text (e.g. "Here is a polite response email:") before the real email.
def clean_customer_email_body(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```\w*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text.strip())

    lower = text.lower()
    marker = "dear customer"
    idx = lower.find(marker)
    if idx >= 0:
        return text[idx:].strip()

    lines = text.splitlines()
    preamble_starts = (
        "here is",
        "here's",
        "below is",
        "sure,",
        "certainly",
        "of course",
    )
    while lines:
        first = lines[0].strip().lower()
        if any(first.startswith(p) for p in preamble_starts) or not first:
            lines.pop(0)
        else:
            break
    return "\n".join(lines).strip()


# Format a numeric amount using Indian lakh grouping (e.g. 125000 -> 1,25,000).
def format_inr(amount: float) -> str:
    n = int(round(amount))
    s = str(n)
    if len(s) <= 3:
        return s
    last_three = s[-3:]
    rest = s[:-3]
    parts: list[str] = []
    while rest:
        parts.insert(0, rest[-2:])
        rest = rest[:-2]
    return ",".join(parts + [last_three])


# Only include API data for entities that passed validation (maps reply to queried customer/account).
def filter_api_results_by_validation(
    api_results: list[APIExecutionResult],
    validation_results: list[ValidationResult],
) -> list[APIExecutionResult]:
    valid_accounts = {
        v.value for v in validation_results if v.entity_type == "account" and v.valid
    }
    valid_cards = {
        v.value for v in validation_results if v.entity_type == "card" and v.valid
    }
    filtered: list[APIExecutionResult] = []
    for result in api_results:
        if not result.success or not result.data:
            continue
        data = result.data
        if "available_balance" in data:
            acct = data.get("account_number")
            # Balance must be for the same account number that was validated in DB.
            if acct in valid_accounts:
                filtered.append(result)
        elif "transactions" in data:
            if data.get("card_number") in valid_cards:
                filtered.append(result)
        elif "reference" in data and "download_url" in data:
            if data.get("account_number") in valid_accounts:
                filtered.append(result)
    return filtered


def _customer_mentioned_card(
    extracted_requests: list[ExtractedRequest],
    cleaned_text: str,
) -> bool:
    if any(r.intent == IntentType.CARD_USAGE for r in extracted_requests):
        return True
    accounts = extract_account_numbers(cleaned_text)
    return bool(extract_card_numbers(cleaned_text, accounts))


# Assemble the final customer reply email from API results and validation outcomes.
def build_response_email(
    api_results: list[APIExecutionResult],
    validation_results: list[ValidationResult] | None = None,
    sentiment: SentimentType | None = None,
    opening_line: str | None = None,
    extracted_requests: list[ExtractedRequest] | None = None,
    cleaned_text: str = "",
) -> str:
    """
    Build response like spec Section 12 sample:

    Dear Customer,
    We have processed your request successfully.
    Account Balance:
      - Account Number: XXXX7890
      - Available Balance: INR 1,25,000
    Credit Card Request:
      The credit card number provided could not be validated...
    Thank you,
    Customer Support Team
    """
    validation_results = validation_results or []
    extracted_requests = extracted_requests or []
    all_api_results = list(api_results)
    api_results = filter_api_results_by_validation(api_results, validation_results)
    email_accounts = set(extract_account_numbers(cleaned_text))

    lines: list[str] = ["Dear Customer,", ""]

    if sentiment in (SentimentType.URGENT, SentimentType.NEGATIVE):
        lines.append(
            "We understand your concern and have prioritized your request."
        )
        lines.append("")

    has_success = any(r.success and r.data for r in api_results)
    invalid_cards = [v for v in validation_results if v.entity_type == "card" and not v.valid]
    invalid_accounts = [
        v for v in validation_results if v.entity_type == "account" and not v.valid
    ]
    show_card_errors = invalid_cards and _customer_mentioned_card(
        extracted_requests, cleaned_text
    )

    if opening_line is None:
        if has_success and (not invalid_accounts and not show_card_errors):
            opening_line = "We have processed your request successfully."
        elif has_success:
            opening_line = "We have partially processed your request."
        else:
            opening_line = "Thank you for contacting us."

    lines.append(opening_line)
    lines.append("")

    for result in api_results:
        if not result.success or not result.data:
            continue
        data = result.data

        if "available_balance" in data:
            # Values come from PostgreSQL via balance API (not hardcoded).
            acct_full = str(data.get("account_number", ""))
            acct = mask_account(acct_full)
            currency = data.get("currency", "INR")
            balance = format_inr(float(data["available_balance"]))
            customer_name = data.get("customer_name")
            lines.append("Account Balance:")
            if customer_name:
                lines.append(f"  - Customer Name: {customer_name}")
            lines.append(f"  - Account Number: {acct}")
            lines.append(f"  - Available Balance: {currency} {balance}")
            lines.append("")

        if "transactions" in data:
            card = mask_card(str(data.get("card_number", "")))
            txns = data.get("transactions") or []
            customer_name = data.get("customer_name")
            lines.append("Credit Card Transactions:")
            if customer_name:
                lines.append(f"  - Customer Name: {customer_name}")
            lines.append(f"  - Card Number: {card}")
            if txns:
                lines.append(f"  - Last {len(txns)} transaction(s):")
                for tx in txns:
                    amt = format_inr(float(tx.get("amount", 0)))
                    lines.append(
                        f"    - {tx.get('date')} | {tx.get('merchant')} | INR {amt}"
                    )
            else:
                lines.append("  - No transactions found for this card.")
            lines.append("")

        if "reference" in data and "download_url" in data:
            acct = mask_account(str(data.get("account_number", "")))
            customer_name = data.get("customer_name")
            lines.append("Bank Statement:")
            if customer_name:
                lines.append(f"  - Customer Name: {customer_name}")
            lines.append(f"  - Account Number: {acct}")
            lines.append(f"  - Period: {data.get('period')}")
            lines.append(f"  - Reference: {data.get('reference')}")
            lines.append(f"  - Download: {data.get('download_url')}")
            lines.append("")

    valid_accounts = {
        v.value for v in validation_results if v.entity_type == "account" and v.valid
    }
    for req in extracted_requests:
        if req.intent != IntentType.STATEMENT_REQUEST:
            continue
        acct = req.account_number
        period = req.statement_period or "April 2026"
        if not acct:
            continue
        stmt_ok = any(
            r.success
            and r.data
            and r.data.get("account_number") == acct
            and "reference" in r.data
            for r in api_results
        )
        if acct in valid_accounts and not stmt_ok:
            failed = next(
                (
                    r
                    for r in all_api_results
                    if r.api_name == "statement" and not r.success
                ),
                None,
            )
            lines.append("Bank Statement:")
            lines.append(f"  - Account Number: {mask_account(acct)}")
            lines.append(f"  - Period: {period}")
            detail = (
                failed.error
                if failed and failed.error
                else "Statement not available for this account and period."
            )
            lines.append(f"  - Status: {detail}")
            lines.append("")

    if show_card_errors:
        lines.append("Credit Card Request:")
        invalid_card_values = [v.value for v in invalid_cards if v.value]
        if len(invalid_card_values) == 1:
            lines.append(
                f"  The credit card number {mask_card(invalid_card_values[0])} could not be validated. "
                "Kindly recheck the card details and resend your request."
            )
        else:
            lines.append(
                "  The credit card number provided could not be validated. Kindly recheck the "
                "card details and resend your request."
            )
        lines.append("")

    if invalid_accounts:
        lines.append("Account Request:")
        requested_accounts = {
            r.account_number
            for r in extracted_requests
            if r.intent
            in (
                IntentType.BALANCE_INQUIRY,
                IntentType.STATEMENT_REQUEST,
            )
            and r.account_number
        }
        for v in invalid_accounts:
            if requested_accounts and v.value not in requested_accounts:
                continue
            if v.value and (
                not requested_accounts or v.value in email_accounts
            ):
                lines.append(
                    f"  The account number {mask_account(v.value)} is not registered with our bank. "
                    "Please verify the account details and resend your request."
                )
            elif v.value:
                lines.append(
                    f"  The account number {mask_account(v.value)} could not be validated."
                )
            else:
                lines.append(
                    "  Account number was not provided. Please share your account number."
                )
        lines.append("")

    if not has_success and not invalid_cards and not invalid_accounts:
        lines.append(
            "We could not identify a supported banking request in your email. "
            "Please specify whether you need balance, card transactions, or a statement."
        )
        lines.append("")

    lines.extend(["Thank you,", "Customer Support Team"])
    return "\n".join(lines)
