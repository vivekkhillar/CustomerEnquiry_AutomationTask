"""Extract and verify banking entities from customer email text."""

from __future__ import annotations

import re

# Standard test accounts in seed data are exactly 10 digits.
ACCOUNT_10_DIGIT = re.compile(r"\b\d{10}\b")

# Masked card (e.g. 4567XXXX8901) or 9-digit / 11–16 digit card (not 10-digit account).
CARD_MASKED = re.compile(r"\b\d{4}X{4}\d{4}\b", re.IGNORECASE)
CARD_NINE_DIGIT = re.compile(r"\b\d{9}\b")
CARD_LONG = re.compile(r"\b\d{11,16}\b")

# Account digits immediately after "account" / "for account" (allow 5–20 digits).
ACCOUNT_NEAR_KEYWORD = re.compile(
    r"(?:account\s*(?:number|no\.?|#)?|for\s+account)\s*[:\-]?\s*(\d{5,20})\b",
    re.IGNORECASE,
)
ACCOUNT_PHRASE_FOR = re.compile(
    r"account\s+(?:details?|information|balance|number)\s+for\s+(\d{5,20})\b",
    re.IGNORECASE,
)
# Card digits after "card" / "for card" (9–16 digits, includes 10-digit test cards).
CARD_CONTEXT = re.compile(
    r"(?:credit\s+)?card|for\s+card|card\s+transactions?",
    re.IGNORECASE,
)
# Account on same line or next line after "below account" / "following account".
ACCOUNT_BELOW = re.compile(
    r"(?:below|following)\s+account\s*[:\-]?\s*(?:\r?\n\s*)?(\d{5,20})\b",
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


# True if this digit string appears only after a card keyword (not an account).
def _digits_only_in_card_context(text: str, digits: str) -> bool:
    normalized = re.sub(r"\s+", "", text).upper()
    needle = re.sub(r"\s+", "", digits)
    idx = normalized.find(needle)
    if idx < 0:
        return False
    prefix = text[: max(0, text.upper().find(needle))].lower()
    account_pos = max(prefix.rfind("account"), prefix.rfind("for account"))
    card_pos = max(
        prefix.rfind("card"),
        prefix.rfind("for card"),
        prefix.rfind("credit card"),
    )
    if card_pos < 0:
        return False
    if account_pos < 0:
        return True
    return card_pos > account_pos


# Find account numbers (keyword-first; skip bare 10-digit runs tied to card context).
def extract_account_numbers(text: str) -> list[str]:
    found: list[str] = []
    for match in ACCOUNT_NEAR_KEYWORD.findall(text):
        if match not in found:
            found.append(match)
    for match in ACCOUNT_PHRASE_FOR.findall(text):
        if match not in found:
            found.append(match)
    for match in ACCOUNT_BELOW.findall(text):
        if match not in found:
            found.append(match)
    if re.search(r"below\s+account|following\s+account", text, re.IGNORECASE):
        for line in text.splitlines():
            digits = re.match(r"^\s*(\d{5,20})\s*$", line.strip())
            if digits and digits.group(1) not in found:
                found.append(digits.group(1))
    for match in ACCOUNT_10_DIGIT.findall(text):
        if match in found:
            continue
        if _digits_only_in_card_context(text, match):
            continue
        found.append(match)
    return found


# Parse statement period from email (e.g. "April 2026").
def extract_statement_period(text: str, default: str = "April 2026") -> str:
    match = STATEMENT_PERIOD.search(text)
    return match.group(0).title() if match else default


CARD_NEAR_KEYWORD = re.compile(
    r"(?:credit\s+)?card\s*(?:number|no\.?|#)?\s*[:\-]?\s*"
    r"(\d{4}X{4}\d{4}|\d{9,16})\b",
    re.IGNORECASE,
)
CARD_FOR_KEYWORD = re.compile(
    r"(?:transactions?\s+)?for\s+(?:credit\s+)?card\s+(\d{9,16})\b",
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
    for match in CARD_FOR_KEYWORD.findall(text):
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
        card = cards[-1]

    return acct, card


# Account number the customer named for balance/statement (not the card digits).
def extract_primary_account(text: str) -> str | None:
    accounts = extract_account_numbers(text)
    return accounts[0] if accounts else None


# Card number the customer named for card usage.
def extract_primary_card(text: str) -> str | None:
    accounts = extract_account_numbers(text)
    cards = extract_card_numbers(text, accounts)
    return cards[-1] if cards else None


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
