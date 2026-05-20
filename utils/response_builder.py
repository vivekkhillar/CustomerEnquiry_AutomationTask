"""
Build customer response emails matching interview spec format (Section 12).

Used by Response Generation Agent (Step 8) when LLM is unavailable or as structured base.
"""

from __future__ import annotations

from typing import Any

from models.schemas import APIExecutionResult, SentimentType, ValidationResult
from utils.masking import mask_account, mask_card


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


# Assemble the final customer reply email from API results and validation outcomes.
def build_response_email(
    api_results: list[APIExecutionResult],
    validation_results: list[ValidationResult] | None = None,
    sentiment: SentimentType | None = None,
    opening_line: str = "We have processed your request successfully.",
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
    lines: list[str] = ["Dear Customer,", ""]

    if sentiment in (SentimentType.URGENT, SentimentType.NEGATIVE):
        lines.append(
            "We understand your concern and have prioritized your request."
        )
        lines.append("")

    lines.append(opening_line)
    lines.append("")

    has_success = False
    for result in api_results:
        if not result.success or not result.data:
            continue
        data = result.data
        has_success = True

        if "available_balance" in data:
            acct = mask_account(str(data.get("account_number", "")))
            currency = data.get("currency", "INR")
            balance = format_inr(float(data["available_balance"]))
            lines.append("Account Balance:")
            lines.append(f"  - Account Number: {acct}")
            lines.append(f"  - Available Balance: {currency} {balance}")
            lines.append("")

        if "transactions" in data:
            card = mask_card(str(data.get("card_number", "")))
            lines.append("Credit Card Transactions:")
            lines.append(f"  - Card Number: {card}")
            for tx in data.get("transactions", []):
                amt = format_inr(float(tx.get("amount", 0)))
                lines.append(
                    f"  - {tx.get('date')} | {tx.get('merchant')} | INR {amt}"
                )
            lines.append("")

        if "reference" in data and "download_url" in data:
            acct = mask_account(str(data.get("account_number", "")))
            lines.append("Bank Statement:")
            lines.append(f"  - Account Number: {acct}")
            lines.append(f"  - Period: {data.get('period')}")
            lines.append(f"  - Reference: {data.get('reference')}")
            lines.append(f"  - Download: {data.get('download_url')}")
            lines.append("")

    invalid_cards = [v for v in validation_results if v.entity_type == "card" and not v.valid]
    invalid_accounts = [
        v for v in validation_results if v.entity_type == "account" and not v.valid
    ]

    if invalid_cards:
        lines.append("Credit Card Request:")
        lines.append(
            "  The credit card number provided could not be validated. Kindly recheck the "
            "card details and resend your request."
        )
        lines.append("")

    if invalid_accounts:
        lines.append("Account Request:")
        for v in invalid_accounts:
            if v.value:
                lines.append(
                    f"  The account number {mask_account(v.value)} could not be validated."
                )
            else:
                lines.append("  Account number was not provided. Please share your account number.")
        lines.append("")

    if not has_success and not invalid_cards and not invalid_accounts:
        lines.append(
            "We could not identify a supported banking request in your email. "
            "Please specify whether you need balance, card transactions, or a statement."
        )
        lines.append("")

    lines.extend(["Thank you,", "Customer Support Team"])
    return "\n".join(lines)
