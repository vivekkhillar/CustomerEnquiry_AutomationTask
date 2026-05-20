"""
Test BankingAPIClient (Step 5).

Works without uvicorn (uses httpx ASGITransport + FastAPI app).
Optional live mode: uvicorn running + python check_client.py --live
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

import httpx

from apis.client import BankingAPIClient
from utils.config_loader import load_settings


# Run validate, balance, transactions, statement, and report via API client.
async def run_tests(client: BankingAPIClient) -> None:
    tests = [
        ("validate_account", client.validate_account("1234567890")),
        ("validate_card invalid", client.validate_card("999999999")),
        ("get_balance", client.get_balance("1234567890")),
        ("get_transactions", client.get_transactions("4567XXXX8901", limit=3)),
        (
            "get_statement",
            client.get_statement("1234567890", "April 2026"),
        ),
        ("get_customer_report", client.get_customer_report("1234567890")),
    ]

    for label, coro in tests:
        result = await coro
        print(f"\n--- {label} ---")
        print(f"success: {result.success}")
        if result.data:
            print(json.dumps(result.data, indent=2))
        if result.error:
            print(f"error: {result.error}")


# Build BankingAPIClient for live HTTP or in-process ASGI (no uvicorn needed).
def make_client(live: bool) -> BankingAPIClient:
    settings = load_settings()
    timeout = float(settings["apis"].get("timeout_seconds", 10))
    base_url = settings["apis"]["base_url"].rstrip("/")

    if live:
        return BankingAPIClient(base_url, timeout)

    # In-process: no uvicorn needed
    from httpx import ASGITransport

    from apis.mock_banking import app

    transport = ASGITransport(app=app)

    class InProcessBankingClient(BankingAPIClient):
        # Override POST to route through ASGI transport instead of real HTTP.
        async def _post(self, path: str, payload: dict) -> object:
            from models.schemas import APIExecutionResult

            api_name = path.rstrip("/").split("/")[-1]
            url = f"http://test{path}"
            try:
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://test", timeout=timeout
                ) as http:
                    response = await http.post(url, json=payload)
                    if response.status_code >= 400:
                        detail = response.json().get("detail", response.text)
                        return APIExecutionResult(
                            api_name=api_name, success=False, error=str(detail)
                        )
                    return APIExecutionResult(
                        api_name=api_name, success=True, data=response.json()
                    )
            except httpx.HTTPError as exc:
                return APIExecutionResult(
                    api_name=api_name, success=False, error=str(exc)
                )

    print("Mode: in-process ASGI (uvicorn not required)\n")
    return InProcessBankingClient(base_url, timeout)


# Create client and run async API client tests (Step 5 verification).
async def main_async(live: bool) -> None:
    if live:
        base = load_settings()["apis"]["base_url"]
        try:
            httpx.get(f"{base.rstrip('/')}/health", timeout=2.0).raise_for_status()
            print(f"Mode: live HTTP -> {base}\n")
        except httpx.HTTPError:
            print("ERROR: uvicorn not running. Start:")
            print("  uvicorn apis.mock_banking:app --reload --port 8000")
            sys.exit(1)
        client = BankingAPIClient(base, float(load_settings()["apis"].get("timeout_seconds", 10)))
    else:
        client = make_client(live=False)

    await run_tests(client)
    print("\nStep 5 API client OK")


# Parse --live flag and run check_client tests.
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Use running uvicorn")
    args = parser.parse_args()
    try:
        asyncio.run(main_async(args.live))
    except Exception as exc:
        print("\nERROR:", exc)
        print("  1. docker compose up -d postgres")
        print("  2. python check_database.py")
        sys.exit(1)


if __name__ == "__main__":
    main()
