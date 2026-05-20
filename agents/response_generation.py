"""Agent 6 — generate professional customer reply (LLM draft or template fallback)."""

from __future__ import annotations

from agents.base import BaseAgent
from agents.state import WorkflowState
from utils.response_builder import build_response_email
from workflows.llm_service import LLMService


class ResponseGenerationAgent(BaseAgent):
    name = "response_generation"

    def __init__(self, llm: LLMService):
        self.llm = llm

    def run(self, state: WorkflowState) -> dict:
        summary = state.get("summary", "")
        sentiment = state.get("sentiment")
        api_results = state.get("api_results") or []
        validation_results = state.get("validation_results") or []

        sentiment_str = sentiment.sentiment.value if sentiment else "neutral"
        failures = [
            f"{v.entity_type}:{v.value} — {v.message}"
            for v in validation_results
            if not v.valid and v.value
        ]

        api_payload = [
            {"api": r.api_name, "success": r.success, "data": r.data, "error": r.error}
            for r in api_results
        ]

        draft = self.llm.generate_response(
            summary=summary,
            sentiment=sentiment_str,
            api_results=api_payload,
            validation_failures=failures,
        )

        if draft and len(draft.strip()) > 50:
            response_email = draft
            source = "LLM"
        else:
            response_email = build_response_email(
                api_results=api_results,
                validation_results=validation_results,
                sentiment=sentiment.sentiment if sentiment else None,
            )
            source = "template"

        return {
            "response_email": response_email,
            "audit_trail": self.audit_message(f"Response generated via {source}"),
        }
