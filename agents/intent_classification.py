"""Agent 2 — detect intents and extract banking entities (account, card, period)."""

from __future__ import annotations

from agents.base import BaseAgent
from agents.state import WorkflowState
from workflows.llm_service import LLMService


class IntentClassificationAgent(BaseAgent):
    name = "intent_classification"

    def __init__(self, llm: LLMService):
        self.llm = llm

    def run(self, state: WorkflowState) -> dict:
        cleaned = state.get("cleaned_text", "")
        requests, summary = self.llm.classify_intents(cleaned)
        intents = [r.intent for r in requests]
        msg = (
            f"Detected {len(requests)} intent(s): "
            + ", ".join(i.value for i in intents)
        )
        if summary:
            msg += f"; summary={summary[:80]}"
        return {
            "extracted_requests": requests,
            "intents": intents,
            "audit_trail": self.audit_message(msg),
        }
