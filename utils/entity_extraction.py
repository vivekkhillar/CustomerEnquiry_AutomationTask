"""Extract and verify banking entities from customer email text."""

from __future__ import annotations

import re

# Standard test accounts in seed data are exactly 10 digits.
ACCOUNT_10_DIGIT = re.compile(r"\b\d{10}\b")

# Masked card (e.g. 4567XXXX8901) or 9-digit / 11–16 digit card (not 10-digit account).
CARD_MASKED = re.compile(r"\b\d{4}X{4}\d{4}\b", re.IGNORECASE)
CARD_NINE_DIGIT = re.compile(r"\b\d{9}\b")
CARD_LONG = re.compile(r"\b\d{11,16}\b")

# Account number after keywords (captures invalid short IDs like 12345).
ACCOUNT_NEAR_KEYWORD = re.compile(
    r"(?:account\s*(?:number|no\.?|#)?|for\s+account)\s*[:\-]?\s*(\d{5,10})\b",
    re.IGNORECASE,
)
ACCOUNT_FOR_NUMBER = re.compile(r"\bfor\s+(\d{5,10})\b", re.IGNORECASE)
# Account on same line or next line after "below account" / "following account".
ACCOUNT_BELOW = re.compile(
    r"(?:below|following)\s+account\s*[:\-]?\s*(?:\r?\n\s*)?(\d{5,10})\b",
    re.IGNORECASE,
)

STATEMENT_PERIOD = re.compile(
    r"(january|february|march|april|may|june|july|august|"
    r"september|october|november|december)\s+\d{4}",
    re.IGNORECASE,
)


# Coerce LLM JSON values (often int) to stripped strings or None.
def normalize_entity_value(value: str | int | float | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not value.is_integer():
            text = str(value).strip()
        else:
            text = str(int(value)).strip()
    else:
        text = str(value).strip()
    if not text or text.lower() in ("null", "none", "n/a"):
        return None
    return text


# Find account numbers mentioned in the email (10-digit + keyword-adjacent).
def extract_account_numbers(text: str) -> list[str]:
    found: list[str] = []
    found.extend(ACCOUNT_10_DIGIT.findall(text))
    for match in ACCOUNT_NEAR_KEYWORD.findall(text):
        if match not in found:
            found.append(match)
    for match in ACCOUNT_FOR_NUMBER.findall(text):
        if match not in found:
            found.append(match)
    for match in ACCOUNT_BELOW.findall(text):
        if match not in found:
            found.append(match)
    if re.search(r"below\s+account|following\s+account", text, re.IGNORECASE):
        for line in text.splitlines():
            digits = re.match(r"^\s*(\d{10})\s*$", line.strip())
            if digits and digits.group(1) not in found:
                found.append(digits.group(1))
    return found


# Parse statement period from email (e.g. "April 2026").
def extract_statement_period(text: str, default: str = "April 2026") -> str:
    match = STATEMENT_PERIOD.search(text)
    return match.group(0).title() if match else default


CARD_NEAR_KEYWORD = re.compile(
    r"(?:credit\s+)?card\s*(?:number|no\.?|#)?\s*[:\-]?\s*"
    r"(\d{4}X{4}\d{4}|\d{9}|\d{11,16})\b",
    re.IGNORECASE,
)

CARD_TX_COUNT = re.compile(
    r"last\s+(\d+)\s+transactions?\s+of\s+(?:my\s+)?(?:credit\s+)?card",
    re.IGNORECASE,
)
CARD_TX_COUNT_ALT = re.compile(
    r"last\s+(\d+)\s+(?:credit\s+card\s+)?transactions?",
    re.IGNORECASE,
)


# Find card numbers; exclude values that are account numbers.
def extract_card_numbers(text: str, account_numbers: list[str] | None = None) -> list[str]:
    accounts_set = set(account_numbers or [])
    cards: list[str] = []
    cards.extend(CARD_MASKED.findall(text))
    for match in CARD_NEAR_KEYWORD.findall(text):
        if match not in accounts_set:
            cards.append(match)
    for pattern in (CARD_NINE_DIGIT, CARD_LONG):
        for value in pattern.findall(text):
            if value not in accounts_set:
                cards.append(value)
    return list(dict.fromkeys(cards))


# Parse "last N transactions" count for card_usage (default 5).
def extract_card_transaction_count(text: str, default: int = 5) -> int:
    for pattern in (CARD_TX_COUNT, CARD_TX_COUNT_ALT):
        match = pattern.search(text)
        if match:
            return max(1, min(int(match.group(1)), 20))
    return default


# Return True if the entity string appears in the email (anti-hallucination check).
def entity_appears_in_text(entity: str | int | float | None, email_text: str) -> bool:
    needle = normalize_entity_value(entity)
    if not needle:
        return False
    normalized = re.sub(r"\s+", "", email_text).upper()
    needle_norm = re.sub(r"\s+", "", needle).upper()
    return needle_norm in normalized


# Attach account/card from email text when LLM omitted or invented wrong values.
def align_request_entities(
    intent: str,
    account_number: str | None,
    card_number: str | None,
    email_text: str,
) -> tuple[str | None, str | None]:
    accounts = extract_account_numbers(email_text)
    cards = extract_card_numbers(email_text, accounts)

    acct = normalize_entity_value(account_number)
    card = normalize_entity_value(card_number)

    if acct and not entity_appears_in_text(acct, email_text):
        acct = None
    if card and not entity_appears_in_text(card, email_text):
        card = None

    if intent in ("balance_enquiry", "statement_request") and not acct and accounts:
        acct = accounts[0]
    if intent == "card_usage" and not card and cards:
        card = cards[0]

    return acct, card


# Align statement period and account from email when LLM omits them.
def align_statement_request(
    account_number: str | None,
    statement_period: str | None,
    email_text: str,
) -> tuple[str | None, str]:
    acct, _ = align_request_entities(
        "statement_request", account_number, None, email_text
    )
    period = extract_statement_period(email_text)
    explicit = normalize_entity_value(statement_period)
    if explicit:
        period = explicit
    return acct, period
