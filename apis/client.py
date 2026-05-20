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


class BankingAPIClient:
    """Async client for core banking REST APIs."""

    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _api_name(self, path: str) -> str:
        return path.rstrip("/").split("/")[-1]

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

    async def validate_account(self, account_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/validate/account",
            {"account_number": account_number},
        )

    async def validate_card(self, card_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/validate/card",
            {"card_number": card_number},
        )

    async def get_balance(self, account_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/account/balance",
            {"account_number": account_number},
        )

    async def get_transactions(
        self, card_number: str, limit: int = 5
    ) -> APIExecutionResult:
        return await self._post(
            "/api/v1/card/transactions",
            {"card_number": card_number, "limit": limit},
        )

    async def get_statement(
        self, account_number: str, period: str
    ) -> APIExecutionResult:
        return await self._post(
            "/api/v1/account/statement",
            {"account_number": account_number, "period": period},
        )

    async def get_customer_report(self, account_number: str) -> APIExecutionResult:
        return await self._post(
            "/api/v1/customer/report",
            {"account_number": account_number},
        )
