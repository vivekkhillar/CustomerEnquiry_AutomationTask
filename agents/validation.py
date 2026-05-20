"""Agent 4 — validate account/card numbers via mock banking APIs."""

from __future__ import annotations

import asyncio
import re

from agents.base import BaseAgent
from agents.state import WorkflowState
from apis.client import BankingAPIClient
from models.schemas import ExtractedRequest, IntentType, ValidationResult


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
        self, requests: list[ExtractedRequest],
        cleaned_text: str = "",
    ) -> list[ValidationResult]:
        seen: set[tuple[str, str]] = set()
        results: list[ValidationResult] = []

        for req in requests:
            if req.account_number:
                key = ("account", req.account_number)
                if key not in seen:
                    seen.add(key)
                    results.append(
                        await self._validate_account(req.account_number)
                    )
            if req.card_number:
                key = ("card", req.card_number)
                if key not in seen:
                    seen.add(key)
                    results.append(await self._validate_card(req.card_number))

            if req.intent == IntentType.STATEMENT_REQUEST and req.account_number:
                key = ("account", req.account_number)
                if key not in seen:
                    seen.add(key)
                    results.append(
                        await self._validate_account(req.account_number)
                    )

        # Validate entities mentioned in email even if LLM missed a second intent
        for account in re.findall(r"\b\d{10}\b", cleaned_text):
            key = ("account", account)
            if key not in seen:
                seen.add(key)
                results.append(await self._validate_account(account))
        for card in re.findall(r"\b\d{9,16}\b", cleaned_text):
            key = ("card", card)
            if key not in seen:
                seen.add(key)
                results.append(await self._validate_card(card))

        return results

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
