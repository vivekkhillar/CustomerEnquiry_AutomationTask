# API Specification — Mock Core Banking

**Implementation status:** ✅ Complete (Step 4). Verified with `python check_api.py`. HTTP client: `apis/client.py` (Step 5).

**Base URL:** `http://127.0.0.1:8000`  
**Format:** JSON REST  
**Auth:** None (simplified for assessment)  
**OpenAPI:** `http://127.0.0.1:8000/docs`

---

## 1. Health check

### `GET /health`

**Response 200:**

```json
{ "status": "ok" }
```

---

## 2. Validate account

### `POST /api/v1/validate/account`

**Request:**

```json
{
  "account_number": "1234567890"
}
```

**Response 200 — valid:**

```json
{
  "status": "VALID",
  "customer_name": "John Doe",
  "account_number": "1234567890"
}
```

**Response 200 — invalid:**

```json
{
  "status": "INVALID",
  "customer_name": null,
  "message": "Account not found"
}
```

---

## 3. Validate card

### `POST /api/v1/validate/card`

**Request:**

```json
{
  "card_number": "4567XXXX8901"
}
```

**Response 200 — valid:**

```json
{
  "status": "VALID",
  "customer_name": "John Doe",
  "card_number": "4567XXXX8901"
}
```

**Response 200 — invalid:**

```json
{
  "status": "INVALID",
  "customer_name": null,
  "message": "Card not found"
}
```

---

## 4. Account balance

### `POST /api/v1/account/balance`

**Request:**

```json
{
  "account_number": "1234567890"
}
```

**Response 200:**

```json
{
  "account_number": "1234567890",
  "available_balance": 125000.0,
  "currency": "INR",
  "customer_name": "John Doe"
}
```

**Response 404:** `{ "detail": "Account not found" }`

---

## 5. Card transactions

### `POST /api/v1/card/transactions`

**Request:**

```json
{
  "card_number": "4567XXXX8901",
  "limit": 5
}
```

| Field | Type | Constraints |
|-------|------|-------------|
| card_number | string | required |
| limit | int | 1–20, default 5 |

**Response 200:**

```json
{
  "card_number": "4567XXXX8901",
  "customer_name": "John Doe",
  "transaction_count": 1,
  "transactions": [
    {
      "date": "2026-04-28",
      "merchant": "Amazon",
      "amount": 2499.0
    }
  ]
}
```

**Response 404:** `{ "detail": "Card not found" }`

---

## 6. Bank statement

### `POST /api/v1/account/statement`

**Request:**

```json
{
  "account_number": "1234567890",
  "period": "April 2026"
}
```

**Response 200:**

```json
{
  "account_number": "1234567890",
  "period": "April 2026",
  "reference": "STMT-APR-2026-1234567890",
  "download_url": "https://bank.example/statements/STMT-APR-2026-1234567890.pdf",
  "customer_name": "John Doe"
}
```

**Response 404:** Statement not available for account/period.

---

## 7. Customer report (extension)

### `POST /api/v1/customer/report`

**Request:**

```json
{
  "account_number": "1234567890"
}
```

**Response 200:** Full profile — customer, account, cards, recent transactions, statements.

---

## 8. Test data reference

| Entity | Valid values | Invalid (demo) |
|--------|--------------|----------------|
| Account | `1234567890`, `9876543210` | `0000000000` |
| Card | `4567XXXX8901`, `4567890123456789`, `987654321` | `999999999` |
| Statement period | `April 2026` (account `1234567890`) | Other periods |

---

## 9. Client usage (`apis/client.py`)

```python
client = BankingAPIClient("http://127.0.0.1:8000", timeout=10)
result = await client.get_balance("1234567890")
# result.success, result.data, result.error
```

---

## 10. Error handling summary

| Condition | HTTP | Client `success` |
|-----------|------|------------------|
| Validation INVALID | 200 | `True` (body has status) |
| Missing account/card | 404 | `False` |
| Timeout | — | `False`, error="API timeout" |
| Server down | — | `False`, connection error |

---

## 11. Related documents

- LLD → [02_LOW_LEVEL_DESIGN.md](02_LOW_LEVEL_DESIGN.md)  
- Demo scenarios → [07_DEMONSTRATION_GUIDE.md](07_DEMONSTRATION_GUIDE.md)
