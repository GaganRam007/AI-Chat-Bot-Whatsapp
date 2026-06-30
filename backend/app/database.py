"""
Database configuration and session helpers.

The app uses SQLite by default for simple local deployments. `SessionLocal` provides
short-lived SQLAlchemy sessions for service functions, and `get_db()` can be used
as a FastAPI dependency when you introduce request-scoped DB access.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base
import os
from typing import Generator

# Define database URL (using SQLite for local deployment readiness)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_ENV = os.getenv("APP_ENV", "development")
DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'test_shop.db')}" if APP_ENV == "test" else f"sqlite:///{os.path.join(BASE_DIR, 'shop.db')}"

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for declarative models
Base = declarative_base()

def get_db() -> Generator:
    """
    FastAPI dependency that yields a DB session and always closes it.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
