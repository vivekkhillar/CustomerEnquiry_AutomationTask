"""
HTTP client for mock banking APIs — Step 5.

Agents use this instead of calling the database directly.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from models.schemas import APIExecutionResult

logger = logging.getLogger(__name__)


# Async HTTP client for mock banking APIs (used by agents, not direct DB access).
class BankingAPIClient:

    # Store mock banking API base URL and HTTP timeout for all requests.
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # Derive short API name from URL path (last segment) for logging and results.
    def _api_name(self, path: str) -> str:
        return path.rstrip("/").split("/")[-1]

    # POST JSON to a banking endpoint; return success/data or error (never raises).
    async def _post(self, path: str, payload: dict[str, Any]) -> APIExecutionResult:
        api_name = self._api_name(path)
        url = f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                if response.status_code >= 400:
                    detail = response.json().get("detail", response.text)
                    logger.warning("API %s failed: %s", api_name, detail)
                    return APIExecutionResult(
                        api_name=api_name,
                        success=False,
                        error=str(detail),
                    )
                return APIExecutionResult(
                    api_name=api_name,
                    success=True,
                    data=response.json(),
                )
        except httpx.TimeoutException:
            logger.error("API %s timeout", api_name)
            return APIExecutionResult(
                api_name=api_name, success=False, error="API timeout"
            )
        except httpx.HTTPError as exc:
            logger.error("API %s error: %s", api_name, exc)
            return APIExecutionResult(
                api_name=api_name, success=False, error=str(exc)
            )

    # Call POST /api/v1/validate/account for the given account number.
    async def validate_account(self, account_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/validate/account",
            {"account_number": account_number},
        )

    # Call POST /api/v1/validate/card for the given card number.
    async def validate_card(self, card_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/validate/card",
            {"card_number": card_number},
        )

    # Call POST /api/v1/account/balance for the given account number.
    async def get_balance(self, account_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/account/balance",
            {"account_number": account_number},
        )

    # Call POST /api/v1/card/transactions with card number and transaction limit.
    async def get_transactions(
        self, card_number: str, limit: int = 5
    ) -> APIExecutionResult:
        return await self._post(
            "/api/v1/card/transactions",
            {"card_number": card_number, "limit": limit},
        )

    # Call POST /api/v1/account/statement for account and statement period.
    async def get_statement(
        self, account_number: str, period: str
    ) -> APIExecutionResult:
        return await self._post(
            "/api/v1/account/statement",
            {"account_number": account_number, "period": period},
        )

    # Call POST /api/v1/customer/report for full customer profile by account.
    async def get_customer_report(self, account_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/customer/report",
            {"account_number": account_number},
        )
