"""
LangGraph orchestrator — Steps 8–9.

Runs seven agents in sequence: understand → intent → sentiment → validate → APIs → response → audit.
"""

from __future__ import annotations

import logging
from typing import Any

from langgraph.graph import END, StateGraph

from agents import (
    APISelectionAgent,
    AuditLoggingAgent,
    EmailUnderstandingAgent,
    IntentClassificationAgent,
    ResponseGenerationAgent,
    SentimentAnalysisAgent,
    ValidationAgent,
)
from agents.state import WorkflowState
from apis.factory import create_banking_client
from models.schemas import EmailInput, ProcessingResult
from utils.config_loader import load_settings
from utils.logging_config import setup_logging
from workflows.llm_service import LLMService

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """End-to-end email processing via LangGraph StateGraph."""

    def __init__(
        self,
        settings: dict[str, Any] | None = None,
        *,
        use_live_api: bool = False,
    ):
        self.settings = settings or load_settings()
        setup_logging(
            self.settings["logging"]["log_dir"],
            self.settings["logging"]["level"],
        )
        self.llm = LLMService(self.settings)
        timeout = float(self.settings["apis"].get("timeout_seconds", 10))
        base_url = self.settings["apis"]["base_url"]
        self.api_client = create_banking_client(
            base_url, timeout, use_live=use_live_api
        )
        log_dir = self.settings["logging"]["log_dir"]

        self._agents = {
            "understand": EmailUnderstandingAgent(self.llm),
            "classify_intent": IntentClassificationAgent(self.llm),
            "analyze_sentiment": SentimentAnalysisAgent(self.llm),
            "validate": ValidationAgent(self.api_client),
            "execute_apis": APISelectionAgent(self.api_client),
            "generate_response": ResponseGenerationAgent(self.llm),
            "audit": AuditLoggingAgent(log_dir),
        }
        self._graph = self._build_graph()

    # Steps Executed mentioned here 

    def _build_graph(self):
        graph = StateGraph(WorkflowState)

        for node_name, agent in self._agents.items():
            graph.add_node(node_name, agent.run)

        graph.set_entry_point("understand")
        graph.add_edge("understand", "classify_intent")
        graph.add_edge("classify_intent", "analyze_sentiment")
        graph.add_edge("analyze_sentiment", "validate")
        graph.add_edge("validate", "execute_apis")
        graph.add_edge("execute_apis", "generate_response")
        graph.add_edge("generate_response", "audit")
        graph.add_edge("audit", END)

        return graph.compile()

    def process_email(self, email: EmailInput) -> ProcessingResult:
        """Run full agentic pipeline for one customer email."""
        initial: WorkflowState = {
            "email": email,
            "audit_trail": [],
        }
        logger.info("Processing email: subject=%s", email.subject[:80] if email.subject else "(none)")
        final = self._graph.invoke(initial)
        return self._to_processing_result(final)

    @staticmethod
    def _to_processing_result(state: WorkflowState) -> ProcessingResult:
        sentiment = state.get("sentiment")
        return ProcessingResult(
            email_id=state.get("email_id"),
            summary=state.get("summary", ""),
            sentiment=sentiment.sentiment if sentiment else None,
            intents=state.get("intents") or [],
            extracted_requests=state.get("extracted_requests") or [],
            validation_results=state.get("validation_results") or [],
            api_results=state.get("api_results") or [],
            response_email=state.get("response_email", ""),
            audit_trail=state.get("audit_trail") or [],
        )
