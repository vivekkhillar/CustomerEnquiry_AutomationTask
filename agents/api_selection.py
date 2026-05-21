"""Agent 5 — plan and execute banking API calls (supports multi-intent + partial failure)."""

from __future__ import annotations

import asyncio

from agents.base import BaseAgent
from agents.state import WorkflowState
from apis.client import BankingAPIClient
from models.schemas import (
    APIExecutionResult,
    ExtractedRequest,
    IntentType,
    ValidationResult,
)


class APISelectionAgent(BaseAgent):
    name = "api_selection"

    def __init__(self, api_client: BankingAPIClient):
        self.api_client = api_client

    def run(self, state: WorkflowState) -> dict:
        requests = state.get("extracted_requests") or []
        validations = state.get("validation_results") or []
        results = asyncio.run(self._execute_all(requests, validations))
        success_count = sum(1 for r in results if r.success)
        audit_parts = [f"Executed {len(results)} API call(s); {success_count} succeeded"]
        for r in results:
            if r.success and r.data and "available_balance" in r.data:
                audit_parts.append(
                    f"balance from DB: account={r.data.get('account_number')} "
                    f"amount={r.data.get('available_balance')} "
                    f"customer={r.data.get('customer_name')}"
                )
            if r.success and r.data and "reference" in r.data:
                audit_parts.append(
                    f"statement from DB: account={r.data.get('account_number')} "
                    f"customer={r.data.get('customer_name')} "
                    f"period={r.data.get('period')} ref={r.data.get('reference')}"
                )
        return {
            "api_results": results,
            "audit_trail": self.audit_message("; ".join(audit_parts)),
        }

    def _is_valid(self, entity_type: str, value: str | None, validations: list[ValidationResult]) -> bool:
        if not value:
            return False
        for v in validations:
            if v.entity_type == entity_type and v.value == value:
                return v.valid
        return False

    async def _execute_all(
        self,
        requests: list[ExtractedRequest],
        validations: list[ValidationResult],
    ) -> list[APIExecutionResult]:
        tasks: list = []
        labels: list[str] = []

        for req in requests:
            if req.intent == IntentType.BALANCE_INQUIRY:
                if self._is_valid("account", req.account_number, validations):
                    tasks.append(self.api_client.get_balance(req.account_number))
                    labels.append("balance")
                elif req.account_number:
                    tasks.append(self._skip_result("balance", "Account not validated"))
                    labels.append("balance_skip")

            elif req.intent == IntentType.CARD_USAGE:
                if self._is_valid("card", req.card_number, validations):
                    tasks.append(
                        self.api_client.get_transactions(
                            req.card_number, req.transaction_count
                        )
                    )
                    labels.append("transactions")
                elif req.card_number:
                    tasks.append(self._skip_result("transactions", "Card not validated"))
                    labels.append("transactions_skip")

            elif req.intent == IntentType.STATEMENT_REQUEST:
                if self._is_valid("account", req.account_number, validations):
                    period = req.statement_period or "April 2026"
                    tasks.append(
                        self.api_client.get_statement(req.account_number, period)
                    )
                    labels.append("statement")
                elif req.account_number:
                    tasks.append(self._skip_result("statement", "Account not validated"))
                    labels.append("statement_skip")

        if not tasks:
            return []

        outcomes = await asyncio.gather(*tasks)
        return list(outcomes)

    async def _skip_result(self, api_name: str, error: str) -> APIExecutionResult:
        return APIExecutionResult(api_name=api_name, success=False, error=error)
