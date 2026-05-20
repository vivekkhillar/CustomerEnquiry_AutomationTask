"""
Mock core banking APIs — Step 4

Run:
  uvicorn apis.mock_banking:app --reload --port 8000

Swagger UI: http://127.0.0.1:8000/docs
"""

from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from apis.dependencies import get_db
from database import repository as repo

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Mock Core Banking APIs",
    description="Simulated banking APIs backed by PostgreSQL (Step 4)",
    version="1.0.0",
)


# --- Request models ---


class AccountValidateRequest(BaseModel):
    account_number: str


class CardValidateRequest(BaseModel):
    card_number: str


class BalanceRequest(BaseModel):
    account_number: str


class TransactionsRequest(BaseModel):
    card_number: str
    limit: int = Field(default=5, ge=1, le=20)


class StatementRequest(BaseModel):
    account_number: str
    period: str


class CustomerReportRequest(BaseModel):
    account_number: str


# --- Endpoints (interview spec §4.6) ---


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/v1/validate/account")
def validate_account(req: AccountValidateRequest, db: Session = Depends(get_db)):
    logger.info("validate_account: %s", req.account_number)
    return repo.validate_account(db, req.account_number)


@app.post("/api/v1/validate/card")
def validate_card(req: CardValidateRequest, db: Session = Depends(get_db)):
    logger.info("validate_card: %s", req.card_number)
    return repo.validate_card(db, req.card_number)


@app.post("/api/v1/account/balance")
def get_account_balance(req: BalanceRequest, db: Session = Depends(get_db)):
    logger.info("get_account_balance: %s", req.account_number)
    result = repo.get_account_balance(db, req.account_number)
    if not result:
        raise HTTPException(status_code=404, detail="Account not found")
    return result


@app.post("/api/v1/card/transactions")
def get_card_transactions(req: TransactionsRequest, db: Session = Depends(get_db)):
    logger.info("get_card_transactions: %s limit=%s", req.card_number, req.limit)
    result = repo.get_card_transactions(db, req.card_number, req.limit)
    if not result:
        raise HTTPException(status_code=404, detail="Card not found")
    return result


@app.post("/api/v1/account/statement")
def get_statement(req: StatementRequest, db: Session = Depends(get_db)):
    logger.info("get_statement: %s period=%s", req.account_number, req.period)
    result = repo.get_statement(db, req.account_number, req.period)
    if not result:
        raise HTTPException(
            status_code=404,
            detail="Statement not available for the given account/period",
        )
    return result


# --- Bonus: full customer report (uses repository from Step 3b) ---


@app.post("/api/v1/customer/report")
def get_customer_report(req: CustomerReportRequest, db: Session = Depends(get_db)):
    logger.info("get_customer_report: %s", req.account_number)
    result = repo.get_customer_report(db, req.account_number)
    if not result:
        raise HTTPException(status_code=404, detail="Customer or account not found")
    return result
