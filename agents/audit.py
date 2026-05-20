"""Agent 7 — persist audit trail to logs/audit.log."""

from __future__ import annotations

import json
import logging

from agents.base import BaseAgent
from agents.state import WorkflowState
from utils.logging_config import get_audit_logger


class AuditLoggingAgent(BaseAgent):
    name = "audit"

    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        self._audit = get_audit_logger(log_dir)

    def run(self, state: WorkflowState) -> dict:
        record = {
            "email_id": state.get("email_id"),
            "intents": [i.value for i in state.get("intents") or []],
            "sentiment": (
                state["sentiment"].sentiment.value
                if state.get("sentiment")
                else None
            ),
            "escalation": (
                state["sentiment"].is_escalation if state.get("sentiment") else False
            ),
            "api_calls": [
                {
                    "api": r.api_name,
                    "success": r.success,
                    "error": r.error,
                }
                for r in state.get("api_results") or []
            ],
            "validation": [
                {"type": v.entity_type, "value": v.value, "valid": v.valid}
                for v in state.get("validation_results") or []
            ],
            "audit_trail": state.get("audit_trail") or [],
        }
        self._audit.info(json.dumps(record, default=str))
        return {
            "audit_trail": self.audit_message(
                f"Audit record written for email_id={state.get('email_id')}"
            ),
        }
