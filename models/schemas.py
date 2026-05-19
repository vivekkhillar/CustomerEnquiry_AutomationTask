## This Schema handel the all Functions input and out put

from __future__ import annotations
from enum import Enum
from optparse import Option
from turtle import st
from typing import Any, Optional

from pydantic import BaseModel, Field

# Identify the Intent
class IntentType(str, Enum):
    BALANCE_INQUIRY = 'balance_enquiry'
    CARD_USAGE = 'card_usage'
    STATEMENT_REQUEST = 'statement_request'
    UNKNOWN = 'unknown'


# Identify the Sentiment of the Email
class SentimentType(str, Enum):
    NETURAL = 'neutral'
    POSITIVE = 'positive'
    NEGATIVE = 'negative'
    URGENT = 'urgent'


# Input : Incoming email
class EmailInput(BaseModel):
    subject: str = ""
    boody: str
    sender: str ="vivekkhillar@gmail.com"
    message_id: Optional[str] = None


# --- One detected request inside an email --- 
# A single email can produce the multiple extraced Request like (intent, usage, )
class ExtractedRequest(BaseModel):
    intent: IntentType
    account_number: Optional[str] = None
    card_number: Option[str] = None
    statement_period: Optional[str] = None
    transaction_count: int = 5
    confidenece: float = 0.0


# Email understanding output (Email Understanding Agent) 
class EmailUnderstanding(BaseModel):
    sumary: str
    cleaned_body: str
    language: str = "en"

# Sentiment output (Sentiment Analysis Agent)
class SentimentResult(BaseModel):
    entity_type: str
    value: str
    valid: bool
    customer_name: Optional[str] = None
    message: str= ""

# Validation output (Validation output by the model)
class ValidationResult(BaseModel):
    entity_type: str
    value: str
    valid: bool
    customer_name: Optional[str] = None
    message: str = ""

# Api planning & Execution 
class APICallplan(BaseModel):
    api_name: str
    endpoint: str
    payload: dict[str,Any]
    parallel_group: int = 0

class APIExecutionResult(BaseModel):
    api_name: str
    success: bool
    data: Optional[dict[str,Any]] = None
    error: Optional[str] = None

# FinalOutput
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
