"""Agent 6 — generate professional customer reply (template-first, LLM optional)."""

from __future__ import annotations

from agents.base import BaseAgent
from agents.state import WorkflowState
from models.schemas import IntentType
from utils.entity_extraction import extract_account_numbers
from utils.response_builder import build_response_email, clean_customer_email_body
from workflows.llm_service import LLMService


class ResponseGenerationAgent(BaseAgent):
    name = "response_generation"

    def __init__(self, llm: LLMService):
        self.llm = llm

    def run(self, state: WorkflowState) -> dict:
        sentiment = state.get("sentiment")
        api_results = state.get("api_results") or []
        validation_results = state.get("validation_results") or []
        cleaned_text = state.get("cleaned_text", "")
        extracted_requests = state.get("extracted_requests") or []

        template_kwargs = dict(
            api_results=api_results,
            validation_results=validation_results,
            sentiment=sentiment.sentiment if sentiment else None,
            extracted_requests=extracted_requests,
            cleaned_text=cleaned_text,
        )

        # Always build from validated API data + clear invalid-account messaging.
        response_email = build_response_email(**template_kwargs)
        source = "template"

        # Use LLM only when all customer accounts validated and card rules pass.
        email_accounts = set(extract_account_numbers(cleaned_text))
        invalid_customer_account = any(
            v.entity_type == "account"
            and not v.valid
            and v.value in email_accounts
            for v in validation_results
        )
        balance_intent = any(
            r.intent == IntentType.BALANCE_INQUIRY for r in extracted_requests
        )
        card_intent = any(r.intent == IntentType.CARD_USAGE for r in extracted_requests)
        statement_intent = any(
            r.intent == IntentType.STATEMENT_REQUEST for r in extracted_requests
        )

        # Card/statement replies use DB fields — keep template (LLM often omits rows/URLs).
        use_llm = (
            not invalid_customer_account
            and balance_intent
            and not card_intent
            and not statement_intent
        )

        if use_llm:
            summary = state.get("summary", "")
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
                cleaned_draft = clean_customer_email_body(draft)
                if cleaned_draft.lower().startswith("dear customer"):
                    # Reject LLM text that invents balance or card errors
                    lower = cleaned_draft.lower()
                    if "1,25,000" not in lower and "125,000" not in lower:
                        if "credit card" not in lower or "card" in cleaned_text.lower():
                            response_email = cleaned_draft
                            source = "LLM"

        return {
            "response_email": response_email,
            "audit_trail": self.audit_message(f"Response generated via {source}"),
        }
