"""Agent 4 — validate account/card numbers via mock banking APIs."""

from __future__ import annotations

import asyncio

from agents.base import BaseAgent
from agents.state import WorkflowState
from apis.client import BankingAPIClient
from models.schemas import ExtractedRequest, ValidationResult
from utils.entity_extraction import extract_account_numbers, extract_card_numbers


class ValidationAgent(BaseAgent):
    name = "validation"

    def __init__(self, api_client: BankingAPIClient):
        self.api_client = api_client

    def run(self, state: WorkflowState) -> dict:
        requests = state.get("extracted_requests") or []
        cleaned = state.get("cleaned_text", "")
        results = asyncio.run(self._validate_all(requests, cleaned))
        valid_count = sum(1 for r in results if r.valid)
        return {
            "validation_results": results,
            "audit_trail": self.audit_message(
                f"Validated {len(results)} entity(ies); {valid_count} valid"
            ),
        }

    async def _validate_all(
        self,
        requests: list[ExtractedRequest],
        cleaned_text: str,
    ) -> list[ValidationResult]:
        seen: set[tuple[str, str]] = set()
        tasks: list[tuple[str, str]] = []

        def schedule(entity_type: str, value: str) -> None:
            key = (entity_type, value)
            if key not in seen:
                seen.add(key)
                tasks.append((entity_type, value))

        for req in requests:
            if req.account_number:
                schedule("account", req.account_number)
            if req.card_number:
                schedule("card", req.card_number)

        email_accounts = extract_account_numbers(cleaned_text)
        email_cards = extract_card_numbers(cleaned_text, email_accounts)
        for num in email_accounts:
            schedule("account", num)
        for num in email_cards:
            schedule("card", num)

        if not tasks:
            return []

        coros = [
            self._validate_account(value)
            if entity_type == "account"
            else self._validate_card(value)
            for entity_type, value in tasks
        ]
        return list(await asyncio.gather(*coros))

    async def _validate_account(self, account_number: str) -> ValidationResult:
        api = await self.api_client.validate_account(account_number)
        valid = (
            api.success
            and api.data
            and api.data.get("status") == "VALID"
        )
        return ValidationResult(
            entity_type="account",
            value=account_number,
            valid=valid,
            customer_name=api.data.get("customer_name") if api.data else None,
            message=api.data.get("message", api.error or "") if api.data else (api.error or ""),
        )

    async def _validate_card(self, card_number: str) -> ValidationResult:
        api = await self.api_client.validate_card(card_number)
        valid = (
            api.success
            and api.data
            and api.data.get("status") == "VALID"
        )
        return ValidationResult(
            entity_type="card",
            value=card_number,
            valid=valid,
            customer_name=api.data.get("customer_name") if api.data else None,
            message=api.data.get("message", api.error or "") if api.data else (api.error or ""),
        )
