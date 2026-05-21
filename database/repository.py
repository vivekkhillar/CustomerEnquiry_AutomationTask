"""
Core banking data access — used by FastAPI mock APIs (Step 4) and tests.

All functions accept a SQLAlchemy Session and return plain dicts (API-friendly).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from database.models import Account, Card, CardTransaction, Customer, Statement


# Strip whitespace from account number before DB lookup.
def normalize_account(account_number: str) -> str:
    return account_number.strip()


# Normalize card number: strip spaces and uppercase for consistent matching.
def normalize_card(card_number: str) -> str:
    return card_number.strip().replace(" ", "").upper()


# Convert SQLAlchemy Decimal columns to float for JSON API responses.
def _decimal_to_float(value: Decimal | float | int) -> float:
    return float(value)


# ---------------------------------------------------------------------------
# Validate Account API
# ---------------------------------------------------------------------------


# Check if account exists; return VALID/INVALID status and customer name.
def validate_account(session: Session, account_number: str) -> dict[str, Any]:
    account_number = normalize_account(account_number)
    account = session.execute(
        select(Account)
        .options(joinedload(Account.customer))
        .where(Account.account_number == account_number)
    ).scalar_one_or_none()

    if not account or not account.customer:
        return {
            "status": "INVALID",
            "customer_name": None,
            "message": "Account not found",
        }

    return {
        "status": "VALID",
        "customer_name": account.customer.full_name,
        "account_number": account.account_number,
    }


# ---------------------------------------------------------------------------
# Validate Card API
# ---------------------------------------------------------------------------


# Check if card exists; return VALID/INVALID status and customer name.
def validate_card(session: Session, card_number: str) -> dict[str, Any]:
    card_number = normalize_card(card_number)
    card = session.execute(
        select(Card)
        .options(joinedload(Card.customer))
        .where(Card.card_number == card_number)
    ).scalar_one_or_none()

    if not card or not card.customer:
        return {
            "status": "INVALID",
            "customer_name": None,
            "message": "Card not found",
        }

    return {
        "status": "VALID",
        "customer_name": card.customer.full_name,
        "card_number": card.card_number,
    }


# ---------------------------------------------------------------------------
# Get Account Balance API
# ---------------------------------------------------------------------------


# Fetch available balance and currency for a valid account number.
def get_account_balance(session: Session, account_number: str) -> dict[str, Any] | None:
    account_number = normalize_account(account_number)
    account = session.execute(
        select(Account)
        .options(joinedload(Account.customer))
        .where(Account.account_number == account_number)
    ).scalar_one_or_none()

    if not account:
        return None

    return {
        "account_number": account.account_number,
        "available_balance": _decimal_to_float(account.available_balance),
        "currency": account.currency,
        "customer_name": account.customer.full_name if account.customer else None,
    }


# ---------------------------------------------------------------------------
# Get Card Transactions API
# ---------------------------------------------------------------------------


# Fetch the most recent card transactions (newest first, capped by limit).
def get_card_transactions(
    session: Session,
    card_number: str,
    limit: int = 5,
) -> dict[str, Any] | None:
    card_number = normalize_card(card_number)
    limit = max(1, min(limit, 20))

    card = (
        session.execute(
            select(Card)
            .options(joinedload(Card.customer), joinedload(Card.transactions))
            .where(Card.card_number == card_number)
        )
        .unique()
        .scalar_one_or_none()
    )

    if not card:
        return None

    transactions = sorted(card.transactions, key=lambda t: t.txn_date, reverse=True)[
        :limit
    ]

    return {
        "card_number": card.card_number,
        "customer_name": card.customer.full_name if card.customer else None,
        "transaction_count": len(transactions),
        "transactions": [
            {
                "date": txn.txn_date.isoformat(),
                "merchant": txn.merchant,
                "amount": _decimal_to_float(txn.amount),
            }
            for txn in transactions
        ],
    }


# ---------------------------------------------------------------------------
# Get Statement API
# ---------------------------------------------------------------------------


# Fetch bank statement metadata (reference, download URL) for account + period.
def get_statement(
    session: Session,
    account_number: str,
    period: str,
) -> dict[str, Any] | None:
    account_number = normalize_account(account_number)
    period = period.strip()

    stmt = session.execute(
        select(Statement)
        .join(Account)
        .options(joinedload(Statement.account).joinedload(Account.customer))
        .where(Account.account_number == account_number, Statement.period == period)
    ).scalar_one_or_none()

    if not stmt or not stmt.account:
        return None

    customer = stmt.account.customer
    return {
        "account_id": stmt.account.id,
        "account_number": stmt.account.account_number,
        "customer_id": customer.id if customer else None,
        "customer_name": customer.full_name if customer else None,
        "period": stmt.period,
        "reference": stmt.reference,
        "download_url": stmt.download_url,
    }


# ---------------------------------------------------------------------------
# Customer detailed report (full profile for one account)
# ---------------------------------------------------------------------------


# Build full customer profile: account, cards, recent transactions, statements.
def get_customer_report(session: Session, account_number: str) -> dict[str, Any] | None:
    account_number = normalize_account(account_number)

    account = (
        session.execute(
            select(Account)
            .options(
                joinedload(Account.customer).joinedload(Customer.cards).joinedload(
                    Card.transactions
                ),
                joinedload(Account.statements),
            )
            .where(Account.account_number == account_number)
        )
        .unique()
        .scalar_one_or_none()
    )

    if not account or not account.customer:
        return None

    customer = account.customer
    cards_report: list[dict[str, Any]] = []

    for card in customer.cards:
        recent = sorted(card.transactions, key=lambda t: t.txn_date, reverse=True)[:5]
        cards_report.append(
            {
                "card_number": card.card_number,
                "recent_transactions": [
                    {
                        "date": t.txn_date.isoformat(),
                        "merchant": t.merchant,
                        "amount": _decimal_to_float(t.amount),
                    }
                    for t in recent
                ],
            }
        )

    return {
        "customer": {
            "full_name": customer.full_name,
            "email": customer.email,
        },
        "account": {
            "account_number": account.account_number,
            "available_balance": _decimal_to_float(account.available_balance),
            "currency": account.currency,
        },
        "cards": cards_report,
        "statements": [
            {
                "period": s.period,
                "reference": s.reference,
                "download_url": s.download_url,
            }
            for s in account.statements
        ],
    }


# ---------------------------------------------------------------------------
# Lookup helpers (by customer email — optional)
# ---------------------------------------------------------------------------


# Look up customer by email with linked accounts and card numbers.
def get_customer_by_email(session: Session, email: str) -> dict[str, Any] | None:
    customer = (
        session.execute(
            select(Customer)
            .options(
                joinedload(Customer.accounts),
                joinedload(Customer.cards).joinedload(Card.transactions),
            )
            .where(func.lower(Customer.email) == email.strip().lower())
        )
        .unique()
        .scalar_one_or_none()
    )

    if not customer:
        return None

    return {
        "customer_id": customer.id,
        "full_name": customer.full_name,
        "email": customer.email,
        "accounts": [
            {
                "account_number": a.account_number,
                "available_balance": _decimal_to_float(a.available_balance),
                "currency": a.currency,
            }
            for a in customer.accounts
        ],
        "cards": [c.card_number for c in customer.cards],
    }
