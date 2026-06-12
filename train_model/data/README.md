# Labeled training data

Add one JSON object per line to `labeled_intents.jsonl`.

## Format

```json
{"email": "Please provide balance for account 1234567890.", "intent": "balance_enquiry"}
{"email": "Show last 5 credit card transactions for card 987654321.", "intent": "card_usage"}
```

## Allowed `intent` values

| Label | Meaning |
|-------|---------|
| `balance_enquiry` | Customer wants account balance |
| `card_usage` | Customer wants credit card transaction history |
| `statement_request` | Customer wants bank statement |
| `unknown` | Not a banking data request |

Optional fields:

- `secondary_intent` — for multi-intent emails (used in chat export only)
- `note` — ignored by trainer; for your reference

## Tips

- Use real customer phrasing (short and long emails).
- Include typos and informal language for robustness.
- Aim for at least **10 examples per intent** before running `train.py`.
- Keep account/card numbers only as examples; the production pipeline still validates against the email text.
