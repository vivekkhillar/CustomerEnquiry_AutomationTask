"""SQLAlchemy ORM models — must match database/seed_data.sql tables."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base


# ORM: bank customer (name, email); owns accounts and cards.
class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(150))

    accounts: Mapped[list["Account"]] = relationship(back_populates="customer")
    cards: Mapped[list["Card"]] = relationship(back_populates="customer")


# ORM: savings/current account linked to a customer.
class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    account_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    available_balance: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR")

    customer: Mapped["Customer"] = relationship(back_populates="accounts")
    statements: Mapped[list["Statement"]] = relationship(back_populates="account")


# ORM: credit card linked to a customer.
class Card(Base):
    __tablename__ = "cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    card_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="cards")
    transactions: Mapped[list["CardTransaction"]] = relationship(back_populates="card")


# ORM: single credit card purchase/charge record.
class CardTransaction(Base):
    __tablename__ = "card_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id"), nullable=False)
    txn_date: Mapped[date] = mapped_column(Date, nullable=False)
    merchant: Mapped[str | None] = mapped_column(String(100))
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    card: Mapped["Card"] = relationship(back_populates="transactions")


# ORM: bank statement metadata for an account and period.
class Statement(Base):
    __tablename__ = "statements"
    __table_args__ = (UniqueConstraint("account_id", "period", name="uq_account_period"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    period: Mapped[str] = mapped_column(String(50), nullable=False)
    reference: Mapped[str | None] = mapped_column(String(100))
    download_url: Mapped[str | None] = mapped_column(Text)

    account: Mapped["Account"] = relationship(back_populates="statements")
