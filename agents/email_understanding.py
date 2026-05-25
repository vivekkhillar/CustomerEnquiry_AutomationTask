"""Agent 1 — preprocess email and produce summary + cleaned text."""

from __future__ import annotations

import uuid

from agents.base import BaseAgent
from agents.state import WorkflowState
from utils.email_processor import preprocess_email
from workflows.llm_service import LLMService


class EmailUnderstandingAgent(BaseAgent):
    name = "email_understanding"

    def __init__(self, llm: LLMService):
        self.llm = llm

    def run(self, state: WorkflowState) -> dict:
        email = state["email"]

        # Preprocess the email
        cleaned, _ = preprocess_email(email.subject, email.body)

        # invoke the LLM to understand the Email body
        understanding = self.llm.understand_email(
            email.subject, email.body, cleaned
        )
        
        email_id = email.message_id or str(uuid.uuid4())[:8]
        return {
            "email_id": email_id,
            "cleaned_text": understanding.cleaned_body,
            "summary": understanding.summary,
            "audit_trail": self.audit_message(
                f"Preprocessed email; summary length={len(understanding.summary)}"
            ),
        }
