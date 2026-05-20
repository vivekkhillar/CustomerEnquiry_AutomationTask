"""Base class for all LangGraph agent nodes."""

from __future__ import annotations

from abc import ABC, abstractmethod

from agents.state import WorkflowState


class BaseAgent(ABC):
    """Each agent reads workflow state and returns a partial state update dict."""

    name: str = "base"

    def audit_message(self, message: str) -> list[str]:
        return [f"[{self.name}] {message}"]

    @abstractmethod
    def run(self, state: WorkflowState) -> dict:
        """Return keys to merge into WorkflowState (e.g. cleaned_text, api_results)."""
