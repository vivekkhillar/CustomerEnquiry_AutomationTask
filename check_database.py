"""Test PostgreSQL repository (Step 3b). Run: python check_database.py"""

import json
import sys

import psycopg2

from database.connection import get_session_factory
from database.repository import (
    get_account_balance,
    get_card_transactions,
    get_customer_report,
    get_statement,
    validate_account,
    validate_card,
)
from utils.config_loader import load_settings


# Verify PostgreSQL is reachable before running repository tests.
def test_raw_connection(db_url: str) -> None:
    try:
        conn = psycopg2.connect(db_url)
        conn.close()
        print("Connection test: OK")
    except psycopg2.OperationalError as exc:
        print("Connection test: FAILED")
        print(f"  Error: {exc}")
        print()
        print("Common fixes:")
        print("  1. Start Docker Desktop, then: docker compose up -d postgres")
        print("  2. Use port 5433 in .env (not 5432) — see docker-compose.yml")
        print("     DATABASE_URL=postgresql://banking_user:banking_pass@127.0.0.1:5433/banking_db")
        print("  3. Recreate container after port change:")
        print("     docker compose down")
        print("     docker compose up -d postgres")
        sys.exit(1)


# Run all repository functions against seed data (Step 3b verification).
def main() -> None:
    settings = load_settings()
    db_url = settings["database"]["url"]
    password = settings["database"].get("password", "")
    safe_url = db_url.replace(password, "****") if password else db_url

    print("Database URL:", safe_url)
    print()

    test_raw_connection(db_url)

    Session = get_session_factory(db_url)

    with Session() as session:
        print("\n1) Validate account 1234567890:")
        print(json.dumps(validate_account(session, "1234567890"), indent=2))

        print("\n2) Validate invalid card 999999999:")
        print(json.dumps(validate_card(session, "999999999"), indent=2))

        print("\n3) Account balance:")
        print(json.dumps(get_account_balance(session, "1234567890"), indent=2))

        print("\n4) Card transactions (4567XXXX8901, limit=3):")
        print(
            json.dumps(
                get_card_transactions(session, "4567XXXX8901", limit=3),
                indent=2,
            )
        )

        print("\n5) Statement April 2026:")
        print(
            json.dumps(
                get_statement(session, "1234567890", "April 2026"),
                indent=2,
            )
        )

        print("\n6) Full customer report:")
        print(json.dumps(get_customer_report(session, "1234567890"), indent=2))

    print("\nStep 3b repository OK")


if __name__ == "__main__":
    main()
