"""Build Ollama Modelfile from labeled JSONL (few-shot custom model)."""

from __future__ import annotations

import json
from pathlib import Path

TRAIN_ROOT = Path(__file__).resolve().parent.parent

SYSTEM_PROMPT = """You are a banking email intent classifier for customer enquiries.

Classify the customer email into exactly ONE primary intent:
- balance_enquiry — customer asks for account balance or available funds
- card_usage — customer asks for credit card transactions or transaction history
- statement_request — customer asks for a bank statement for a period
- unknown — not a balance, card, or statement request
- refund_request — customer asks for a refund for a product or service
- refund_processing — customer asks for information to process a refund

Return ONLY valid JSON in this shape (no markdown, no extra text):
{
  "intent": "balance_enquiry",
  "confidence": 0.95,
  "reason": "one short sentence"
}

Rules:
- "balance", "available funds", "account balance" → balance_enquiry
- "transactions", "card usage", "credit card history", "last N transactions" → card_usage
- "bank statement", "statement for April" → statement_request
- If the email asks for BOTH balance and card transactions, set intent to balance_enquiry and mention the second request in reason.
- If the email asks for a refund, set intent to refund_request and mention the product or service in reason.
- If the email asks for information to process a refund, set intent to refund_processing and mention the product or service in reason.
"""


def _assistant_json(intent: str, reason: str | None = None) -> str:
    default_reasons = {
        "balance_enquiry": "Customer requested account balance.",
        "card_usage": "Customer requested credit card transaction history.",
        "statement_request": "Customer requested a bank statement.",
        "unknown": "Email is not a standard banking data request.",
        "refund_request": "Customer requested a refund for a product or service.",
        "refund_processing": "Customer requested information to process a refund.",
    }
    payload = {
        "intent": intent,
        "confidence": 0.95,
        "reason": reason or default_reasons.get(intent, "Classified from training example."),
    }
    return json.dumps(payload, ensure_ascii=False)


def build_modelfile(
    rows: list[dict],
    *,
    base_model: str,
    temperature: float,
    max_examples: int,
) -> str:
    lines = [
        f"FROM {base_model}",
        "",
        f"PARAMETER temperature {temperature}",
        "",
        "SYSTEM \"\"\"",
        SYSTEM_PROMPT.strip(),
        "\"\"\"",
        "",
    ]

    used = 0
    for row in rows:
        if used >= max_examples:
            break
        email = row["email"].strip()
        intent = row["intent"].strip()
        reason = row.get("note") or None
        assistant = _assistant_json(intent, reason)
        lines.extend(
            [
                'MESSAGE user """',
                email,
                '"""',
                'MESSAGE assistant """',
                assistant,
                '"""',
                "",
            ]
        )
        used += 1

    return "\n".join(lines).rstrip() + "\n"


def write_modelfile(content: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def export_chat_jsonl(rows: list[dict], output_path: Path) -> None:
    """Chat format for future LoRA / external fine-tuning tools."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        for row in rows:
            record = {
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT.strip()},
                    {"role": "user", "content": row["email"].strip()},
                    {
                        "role": "assistant",
                        "content": _assistant_json(
                            row["intent"].strip(),
                            row.get("note"),
                        ),
                    },
                ]
            }
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
