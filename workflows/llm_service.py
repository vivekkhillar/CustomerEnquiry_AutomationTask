"""
LLM service — Step 6 (LangChain + Ollama / LLaMA 3).

Used by LangGraph agents (Steps 8–9). Falls back to rule-based NLP when Ollama is offline.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from models.schemas import (
    EmailUnderstanding,
    ExtractedRequest,
    IntentType,
    SentimentResult,
    SentimentType,
)
from utils.entity_extraction import (
    align_request_entities,
    align_statement_request,
    extract_account_numbers,
    extract_card_numbers,
    extract_card_transaction_count,
    extract_statement_period,
    normalize_entity_value,
)

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

# Map LLM output variants to IntentType values
_INTENT_ALIASES = {
    "balance_enquiry": IntentType.BALANCE_INQUIRY,
    "balance_inquiry": IntentType.BALANCE_INQUIRY,
    "account_balance": IntentType.BALANCE_INQUIRY,
    "card_usage": IntentType.CARD_USAGE,
    "card_transactions": IntentType.CARD_USAGE,
    "credit_card": IntentType.CARD_USAGE,
    "statement_request": IntentType.STATEMENT_REQUEST,
    "statement": IntentType.STATEMENT_REQUEST,
    "unknown": IntentType.UNKNOWN,
    "refund_request": IntentType.REFUND_REQUEST,
    "refund_processing": IntentType.REFUND_PROCESSING,
}


# LangChain + Ollama wrapper; falls back to regex/keyword rules when Ollama is offline.
class LLMService:

    # Load LLM config from settings and initialize Ollama or rule-only mode.
    def __init__(self, settings: dict[str, Any]):
        llm_cfg = settings.get("llm", {})
        self.model = llm_cfg.get("model", "llama3")
        self.base_url = llm_cfg.get("base_url", "http://localhost:11434").rstrip("/")
        self.temperature = float(llm_cfg.get("temperature", 0.1))
        self.fallback_to_rules = llm_cfg.get("fallback_to_rules", True)
        self._chat = None
        self._ollama_server_up = False
        self._fallback_logged = False
        self._init_langchain(llm_cfg.get("provider", "ollama"))

    # Return True if Ollama HTTP API (/api/tags) is reachable at base_url.
    @staticmethod
    def check_ollama_server(base_url: str, timeout: float = 2.0) -> bool:
        try:
            import httpx

            url = f"{base_url.rstrip('/')}/api/tags"
            response = httpx.get(url, timeout=timeout)
            return response.status_code == 200
        except Exception:
            return False

    # Create LangChain ChatOllama (langchain-ollama preferred, community fallback).
    def _create_chat_model(self):
        try:
            from langchain_ollama import ChatOllama

            return ChatOllama(
                model=self.model,
                base_url=self.base_url,
                temperature=self.temperature,
            )
        except ImportError:
            from langchain_community.chat_models import ChatOllama

            return ChatOllama(
                model=self.model,
                base_url=self.base_url,
                temperature=self.temperature,
            )

    # Connect to Ollama and set up ChatOllama; skip if server is down.
    def _init_langchain(self, provider: str) -> None:
        if provider != "ollama":
            logger.warning("Provider %s not supported; using rules only", provider)
            return

        if not self.check_ollama_server(self.base_url):
            logger.info(
                "Ollama server not running at %s — using rule-based fallback. "
                "Start with: ollama serve",
                self.base_url,
            )
            return

        try:
            self._chat = self._create_chat_model()
            self._ollama_server_up = True
            logger.info("LangChain + Ollama ready: %s @ %s", self.model, self.base_url)
        except Exception as exc:
            logger.warning("Could not initialize ChatOllama: %s", exc)
            self._chat = None

    # True when Ollama is running and ChatOllama model is ready for inference.
    @property
    def llm_available(self) -> bool:
        return self._ollama_server_up and self._chat is not None

    # Log rule-based fallback message once per service instance (avoid spam).
    def _log_fallback_once(self) -> None:
        if not self._fallback_logged:
            logger.info("Using rule-based NLP fallback for this request")
            self._fallback_logged = True

    # Read a prompt template from prompts/ and fill in placeholders.
    def _load_prompt(self, filename: str, **kwargs: str) -> str:
        template = (PROMPTS_DIR / filename).read_text(encoding="utf-8")
        return template.format(**kwargs)

    # Send prompt to LLM and return plain-text response, or None on failure.
    def _invoke_text(self, prompt: str) -> str | None:
        if not self.llm_available:
            return None
        try:
            response = self._chat.invoke(prompt)
            return response.content.strip() if hasattr(response, "content") else str(response).strip()
        except Exception as exc:
            logger.warning("LLM invoke failed, switching to rules: %s", exc)
            self._chat = None
            self._ollama_server_up = False
            return None

    # Invoke LLM and parse first JSON object from the response text.
    def _invoke_json(self, prompt: str) -> dict[str, Any] | None:
        text = self._invoke_text(prompt)
        if not text:
            return None
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            return None
        try:
            return json.loads(match.group())
        except json.JSONDecodeError as exc:
            logger.warning("LLM JSON parse error: %s", exc)
            return None

    # -------------------------------------------------------------------------
    # Email understanding
    # -------------------------------------------------------------------------

    # Summarize email (LLM or truncated cleaned text) for downstream agents.
    def understand_email(self, subject: str, body: str, cleaned: str) -> EmailUnderstanding:
        summary = cleaned[:200] + ("..." if len(cleaned) > 200 else "")
        if self._chat:
            prompt = self._load_prompt("email_summary.txt", email_text=cleaned)
            llm_summary = self._invoke_text(prompt)
            if llm_summary:
                summary = llm_summary
                logger.info("Email summary via LangChain")
        return EmailUnderstanding(summary=summary, cleaned_body=cleaned)

    # -------------------------------------------------------------------------
    # Intent classification + entity extraction
    # -------------------------------------------------------------------------

    # Detect one or more intents and entities; returns (requests, summary).
    def classify_intents(self, email_text: str) -> tuple[list[ExtractedRequest], str]:
        prompt = self._load_prompt("intent_classification.txt", email_text=email_text)
        data = self._invoke_json(prompt)
        if data and "intents" in data:
            raw = data["intents"]
            if isinstance(raw, dict):
                raw = [raw]
            requests = self._parse_intents(raw, email_text)
            requests = self._deduplicate_intents(requests)
            requests = self._ensure_multi_intents(requests, email_text)
            requests = self._reconcile_with_rules(requests, email_text)
            summary = data.get("summary", "")
            if requests:
                logger.info("Intents via LangChain: %s", [r.intent.value for r in requests])
                return requests, summary

        if self.fallback_to_rules:
            self._log_fallback_once()
            return self._deduplicate_intents(
                self._rule_based_intents(email_text)
            ), email_text[:150]

        return [ExtractedRequest(intent=IntentType.UNKNOWN, confidence=0.3)], ""

    # -------------------------------------------------------------------------
    # Sentiment analysis
    # -------------------------------------------------------------------------

    # Classify customer tone (neutral/positive/negative/urgent) and escalation flag.
    def analyze_sentiment(self, email_text: str) -> SentimentResult:
        prompt = self._load_prompt("sentiment_analysis.txt", email_text=email_text)
        data = self._invoke_json(prompt)
        if data:
            try:
                sentiment = SentimentType(data.get("sentiment", "neutral").lower())
                return SentimentResult(
                    sentiment=sentiment,
                    is_escalation=bool(data.get("is_escalation", False)),
                    reasoning=data.get("reasoning", ""),
                )
            except ValueError:
                pass

        if self.fallback_to_rules:
            return self._rule_based_sentiment(email_text)

        return SentimentResult(sentiment=SentimentType.NEUTRAL)

    # -------------------------------------------------------------------------
    # Response generation
    # -------------------------------------------------------------------------

    # Draft customer reply email via LLM using API results and validation failures.
    def generate_response(
        self,
        summary: str,
        sentiment: str,
        api_results: list[dict[str, Any]],
        validation_failures: list[str],
    ) -> str | None:
        if not self._chat:
            return None
        prompt = self._load_prompt(
            "response_generation.txt",
            summary=summary,
            sentiment=sentiment,
            api_results=json.dumps(api_results, indent=2, default=str),
            validation_failures=json.dumps(validation_failures),
        )
        return self._invoke_text(prompt)

    # -------------------------------------------------------------------------
    # Parsing helpers
    # -------------------------------------------------------------------------

    # Convert LLM JSON intent list into validated ExtractedRequest objects.
    @staticmethod
    def _parse_intents(raw: list[dict], email_text: str) -> list[ExtractedRequest]:
        results: list[ExtractedRequest] = []
        for item in raw:
            key = str(item.get("intent", "unknown")).lower().replace(" ", "_")
            intent = _INTENT_ALIASES.get(key, IntentType.UNKNOWN)
            acct = normalize_entity_value(item.get("account_number"))
            card = normalize_entity_value(item.get("card_number"))
            acct, card = align_request_entities(key, acct, card, email_text)
            period = normalize_entity_value(item.get("statement_period"))
            if intent == IntentType.STATEMENT_REQUEST:
                acct, period = align_statement_request(acct, period, email_text)
            results.append(
                ExtractedRequest(
                    intent=intent,
                    account_number=acct,
                    card_number=card,
                    statement_period=period,
                    transaction_count=int(item.get("transaction_count") or 5),
                    confidence=float(item.get("confidence") or 0.8),
                )
            )
        return results

    # True when the email clearly asks for more than one banking action.
    @staticmethod
    def _has_multi_intent_cue(text: str) -> bool:
        text_lower = text.lower()
        cues = (
            "and also",
            "as well as",
            "in addition",
            "additionally",
            "along with",
            "plus ",
            " plus",
            "both ",
            "as well",
        )
        if any(c in text_lower for c in cues):
            return True
        has_balance = any(
            k in text_lower
            for k in ("balance", "account balance", "savings account")
        )
        has_card = any(
            k in text_lower
            for k in ("credit card", "card transaction", "transactions", "card usage")
        )
        has_statement = any(k in text_lower for k in ("statement", "bank statement"))
        kinds = sum([has_balance, has_card, has_statement])
        return kinds >= 2

    # Merge duplicate intent objects (same intent type) from LLM output.
    @staticmethod
    def _deduplicate_intents(
        requests: list[ExtractedRequest],
    ) -> list[ExtractedRequest]:
        by_intent: dict[IntentType, ExtractedRequest] = {}
        for req in requests:
            existing = by_intent.get(req.intent)
            if existing is None:
                by_intent[req.intent] = req
                continue
            updates: dict[str, Any] = {}
            if not existing.account_number and req.account_number:
                updates["account_number"] = req.account_number
            if not existing.card_number and req.card_number:
                updates["card_number"] = req.card_number
            if not existing.statement_period and req.statement_period:
                updates["statement_period"] = req.statement_period
            if req.confidence > existing.confidence:
                updates["confidence"] = req.confidence
            if req.transaction_count != 5 and existing.transaction_count == 5:
                updates["transaction_count"] = req.transaction_count
            if updates:
                by_intent[req.intent] = existing.model_copy(update=updates)
        return list(by_intent.values())

    # Drop LLM hallucinated extra intents when rules detect a single clear request.
    @staticmethod
    def _reconcile_with_rules(
        requests: list[ExtractedRequest], email_text: str
    ) -> list[ExtractedRequest]:
        if not requests:
            return requests
        rule_requests = [
            r
            for r in LLMService._rule_based_intents(email_text)
            if r.intent != IntentType.UNKNOWN
        ]
        rule_types = {r.intent for r in rule_requests}
        if len(rule_types) != 1 or LLMService._has_multi_intent_cue(email_text):
            return requests
        only_rule = next(iter(rule_types))
        filtered = [r for r in requests if r.intent == only_rule]
        if filtered and len(filtered) < len(requests):
            logger.info(
                "Reconciled intents to single rule-backed intent: %s",
                only_rule.value,
            )
            return LLMService._deduplicate_intents(filtered)
        return requests

    # Add missing intents when LLM returns only one but email asks for balance + card (+ statement).
    @staticmethod
    def _ensure_multi_intents(
        requests: list[ExtractedRequest], email_text: str
    ) -> list[ExtractedRequest]:
        rule_requests = LLMService._rule_based_intents(email_text)
        rule_types = {
            r.intent for r in rule_requests if r.intent != IntentType.UNKNOWN
        }
        if len(rule_types) < 2 and not LLMService._has_multi_intent_cue(email_text):
            return requests

        present = {r.intent for r in requests}
        merged = list(requests)

        for rule in rule_requests:
            if rule.intent == IntentType.UNKNOWN:
                continue
            if rule.intent not in present:
                merged.append(rule)
                present.add(rule.intent)
                logger.info(
                    "Added missing intent from rules: %s", rule.intent.value
                )
                continue

            for i, existing in enumerate(merged):
                if existing.intent != rule.intent:
                    continue
                updates: dict[str, Any] = {}
                if rule.intent == IntentType.BALANCE_INQUIRY and not existing.account_number:
                    updates["account_number"] = rule.account_number
                if rule.intent == IntentType.CARD_USAGE:
                    if not existing.card_number and rule.card_number:
                        updates["card_number"] = rule.card_number
                    if rule.transaction_count != 5:
                        updates["transaction_count"] = rule.transaction_count
                if rule.intent == IntentType.STATEMENT_REQUEST:
                    if not existing.account_number and rule.account_number:
                        updates["account_number"] = rule.account_number
                    if rule.statement_period:
                        updates["statement_period"] = rule.statement_period
                if updates:
                    merged[i] = existing.model_copy(update=updates)
                break

        return LLMService._deduplicate_intents(merged)

    # Detect intents via keywords and regex when Ollama is unavailable.
    @staticmethod
    def _rule_based_intents(text: str) -> list[ExtractedRequest]:
        text_lower = text.lower()
        requests: list[ExtractedRequest] = []

        accounts = extract_account_numbers(text)
        cards = extract_card_numbers(text, accounts)

        has_balance = any(
            k in text_lower
            for k in (
                "balance",
                "account balance",
                "savings account",
                "account details",
                "account information",
            )
        )
        has_card = any(
            k in text_lower
            for k in ("credit card", "card transaction", "transactions", "card usage")
        )
        has_statement = any(k in text_lower for k in ("statement", "bank statement"))

        period = extract_statement_period(text)

        card_tx_count = extract_card_transaction_count(text)

        if has_balance:
            requests.append(
                ExtractedRequest(
                    intent=IntentType.BALANCE_INQUIRY,
                    account_number=accounts[0] if accounts else None,
                    transaction_count=5,
                    confidence=0.9,
                )
            )
        if has_card:
            card_num = cards[-1] if cards else None
            if has_balance and accounts:
                others = [c for c in cards if c != accounts[0]]
                card_num = others[-1] if others else card_num
            requests.append(
                ExtractedRequest(
                    intent=IntentType.CARD_USAGE,
                    card_number=card_num,
                    transaction_count=card_tx_count,
                    confidence=0.9,
                )
            )
        if has_statement:
            requests.append(
                ExtractedRequest(
                    intent=IntentType.STATEMENT_REQUEST,
                    account_number=accounts[0] if accounts else None,
                    statement_period=period,
                    confidence=0.9,
                )
            )
        if not requests:
            requests.append(ExtractedRequest(intent=IntentType.UNKNOWN, confidence=0.3))
        return requests

    # Classify sentiment via keyword lists when Ollama is unavailable.
    @staticmethod
    def _rule_based_sentiment(text: str) -> SentimentResult:
        text_lower = text.lower()
        urgent_words = ("urgent", "immediately", "asap", "right now", "escalate")
        negative_words = ("angry", "frustrated", "disappointed", "terrible", "worst")
        positive_words = ("thank", "appreciate", "grateful", "pleased", "kindly")

        if any(w in text_lower for w in urgent_words):
            return SentimentResult(
                sentiment=SentimentType.URGENT,
                is_escalation=True,
                reasoning="Urgent language detected (rule-based)",
            )
        if any(w in text_lower for w in negative_words):
            return SentimentResult(
                sentiment=SentimentType.NEGATIVE,
                is_escalation=True,
                reasoning="Negative tone detected (rule-based)",
            )
        if any(w in text_lower for w in positive_words):
            return SentimentResult(
                sentiment=SentimentType.POSITIVE,
                reasoning="Polite/positive tone (rule-based)",
            )
        return SentimentResult(
            sentiment=SentimentType.NEUTRAL,
            reasoning="Neutral tone (rule-based)",
        )
