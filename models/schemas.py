"""Pydantic models for pipeline inputs/outputs between agents and APIs."""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

# Supported customer request types detected from email content.
class IntentType(str, Enum):
    BALANCE_INQUIRY = 'balance_enquiry'
    CARD_USAGE = 'card_usage'
    STATEMENT_REQUEST = 'statement_request'
    UNKNOWN = 'unknown'
    REFUND_REQUEST = 'refund_request'
    REFUND_PROCESSING = 'refund_processing'


# Customer email tone used for response wording and escalation.
class SentimentType(str, Enum):
    NEUTRAL = 'neutral'
    POSITIVE = 'positive'
    NEGATIVE = 'negative'
    URGENT = 'urgent'


# Raw incoming email from Gmail IMAP or sample JSON.
class EmailInput(BaseModel):
    subject: str = ""
    body: str
    sender: str = "customer@example.com"
    message_id: Optional[str] = None


# One detected banking request inside an email (multi-intent = multiple objects).
class ExtractedRequest(BaseModel):
    intent: IntentType
    account_number: Optional[str] = None
    card_number: Optional[str] = None
    statement_period: Optional[str] = None
    transaction_count: int = 5
    confidence: float = 0.0


# Output of email understanding step: short summary + cleaned body text.
class EmailUnderstanding(BaseModel):
    summary: str
    cleaned_body: str
    language: str = "en"


# Output of sentiment analysis: tone, escalation flag, and reasoning.
class SentimentResult(BaseModel):
    sentiment: SentimentType
    is_escalation: bool = False
    reasoning: str = ""


# Result of validating an account or card number against core banking.
class ValidationResult(BaseModel):
    entity_type: str
    value: str
    valid: bool
    customer_name: Optional[str] = None
    message: str = ""

# Planned banking API call (endpoint, payload, parallel execution group).
class APICallplan(BaseModel):
    api_name: str
    endpoint: str
    payload: dict[str,Any]
    parallel_group: int = 0

# Result of one banking API call (success flag, response data, or error).
class APIExecutionResult(BaseModel):
    api_name: str
    success: bool
    data: Optional[dict[str,Any]] = None
    error: Optional[str] = None

# Final pipeline output: intents, API results, response email, audit trail.
class ProcessingResult(BaseModel):
    email_id: Optional[str] =None
    summary: str = ""
    sentiment: Optional[SentimentType] = None
    intents: list[IntentType] = Field(default_factory=list)
    extracted_requests: list[ExtractedRequest] = Field(default_factory=list)
    validation_results: list[ValidationResult] = Field(default_factory=list)
    api_results: list[APIExecutionResult] = Field(default_factory=list)
    response_email: str = ""
    audit_trail: list[str] = Field(default_factory=list)
