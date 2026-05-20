"""Agent 3 — sentiment analysis and escalation detection."""

from __future__ import annotations

from agents.base import BaseAgent
from agents.state import WorkflowState
from workflows.llm_service import LLMService


class SentimentAnalysisAgent(BaseAgent):
    name = "sentiment_analysis"

    def __init__(self, llm: LLMService):
        self.llm = llm

    def run(self, state: WorkflowState) -> dict:
        cleaned = state.get("cleaned_text", "")
        sentiment = self.llm.analyze_sentiment(cleaned)
        return {
            "sentiment": sentiment,
            "audit_trail": self.audit_message(
                f"Sentiment={sentiment.sentiment.value}, "
                f"escalation={sentiment.is_escalation}"
            ),
        }
