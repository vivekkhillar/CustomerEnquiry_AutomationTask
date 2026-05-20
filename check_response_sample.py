"""
Demo: Section 12 sample expected response (Scenario 5 — partial failure).

Run:
  docker compose up -d postgres
  python check_response_sample.py
"""

import asyncio

import httpx
from httpx import ASGITransport

from apis.client import BankingAPIClient
from apis.mock_banking import app
from models.schemas import APIExecutionResult, ValidationResult
from utils.config_loader import load_settings
from utils.response_builder import build_response_email


# Create in-process BankingAPIClient (no uvicorn) for Scenario 5 demo.
def _make_client(settings: dict) -> BankingAPIClient:
    timeout = float(settings["apis"].get("timeout_seconds", 10))
    transport = ASGITransport(app=app)
    base = BankingAPIClient(settings["apis"]["base_url"], timeout)

    class InProcessClient(BankingAPIClient):
        # Route API calls through ASGI transport for in-process testing.
        async def _post(self, path: str, payload: dict):
            from models.schemas import APIExecutionResult

            api_name = path.rstrip("/").split("/")[-1]
            async with httpx.AsyncClient(
                transport=transport, base_url="http://test", timeout=timeout
            ) as http:
                response = await http.post(f"http://test{path}", json=payload)
                if response.status_code >= 400:
                    detail = response.json().get("detail", response.text)
                    return APIExecutionResult(
                        api_name=api_name, success=False, error=str(detail)
                    )
                return APIExecutionResult(
                    api_name=api_name, success=True, data=response.json()
                )

    return InProcessClient(settings["apis"]["base_url"], timeout)


# Demo Scenario 5: valid account balance + invalid card → partial response email.
async def scenario_5_sample() -> None:
    settings = load_settings()
    client = _make_client(settings)

    account = "1234567890"
    invalid_card = "999999999"

    val_acct = await client.validate_account(account)
    val_card = await client.validate_card(invalid_card)
    balance = await client.get_balance(account)

    validation_results = [
        ValidationResult(
            entity_type="account",
            value=account,
            valid=val_acct.success and val_acct.data.get("status") == "VALID",
            customer_name=val_acct.data.get("customer_name") if val_acct.data else None,
        ),
        ValidationResult(
            entity_type="card",
            value=invalid_card,
            valid=False,
            message="Card not found",
        ),
    ]

    api_results: list[APIExecutionResult] = []
    if balance.success:
        api_results.append(balance)

    response = build_response_email(
        api_results=api_results,
        validation_results=validation_results,
    )

    print("=" * 60)
    print("Section 12 — Sample Expected Response (Scenario 5)")
    print("=" * 60)
    print(response)
    print("=" * 60)


# Entry point: print Section 12 sample response for partial validation failure.
def main() -> None:
    try:
        asyncio.run(scenario_5_sample())
    except Exception as exc:
        print("ERROR:", exc)
        print("Start: docker compose up -d postgres")
        print("Optional: uvicorn apis.mock_banking:app --port 8000")
        print("Or use in-process: python check_client.py first to verify APIs")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
