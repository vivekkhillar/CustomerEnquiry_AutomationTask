"""Factory for BankingAPIClient — live HTTP or in-process ASGI (no uvicorn required)."""

from __future__ import annotations

import httpx

from apis.client import BankingAPIClient
from models.schemas import APIExecutionResult


def create_banking_client(
    base_url: str,
    timeout: float = 10.0,
    *,
    use_live: bool = False,
) -> BankingAPIClient:
    """
    Build API client for agents.

    use_live=False: route through FastAPI app via ASGI (needs Postgres via get_db).
    use_live=True: HTTP to running uvicorn.
    """
    base_url = base_url.rstrip("/")
    if use_live:
        return BankingAPIClient(base_url, timeout)

    from httpx import ASGITransport

    from apis.mock_banking import app

    transport = ASGITransport(app=app)

    class InProcessBankingClient(BankingAPIClient):
        async def _post(self, path: str, payload: dict) -> APIExecutionResult:
            api_name = path.rstrip("/").split("/")[-1]
            url = f"http://test{path}"
            try:
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                    timeout=self.timeout,
                ) as http:
                    response = await http.post(url, json=payload)
                    if response.status_code >= 400:
                        detail = response.json().get("detail", response.text)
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
            except httpx.HTTPError as exc:
                return APIExecutionResult(
                    api_name=api_name, success=False, error=str(exc)
                )

    return InProcessBankingClient(base_url, timeout)
