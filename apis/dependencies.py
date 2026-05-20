"""FastAPI dependencies — database session per request."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy.orm import Session

from database.connection import get_session_factory
from utils.config_loader import load_settings


@lru_cache
def _session_factory():
    settings = load_settings()
    return get_session_factory(settings["database"]["url"])


def get_db() -> Generator[Session, None, None]:
    SessionLocal = _session_factory()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
