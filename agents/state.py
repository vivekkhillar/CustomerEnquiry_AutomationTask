"""Shared LangGraph workflow state passed between agent nodes."""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from models.schemas import (
    APIExecutionResult,
    EmailInput,
    ExtractedRequest,
    IntentType,
    SentimentResult,
    ValidationResult,
)


class WorkflowState(TypedDict, total=False):
    """State object mutated by each agent node in the pipeline."""

    email: EmailInput
    email_id: str
    cleaned_text: str
    summary: str
    extracted_requests: list[ExtractedRequest]
    intents: list[IntentType]
    sentiment: SentimentResult
    validation_results: list[ValidationResult]
    api_results: list[APIExecutionResult]
    response_email: str
    audit_trail: Annotated[list[str], operator.add]
