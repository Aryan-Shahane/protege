"""Database tables. Each feature adds the tables it needs."""
from datetime import date, datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# F1 · Accounts and course workspace

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    name: str
    password_hash: str
    plan: str = "free"  # free | pass | monthly
    created_at: datetime = Field(default_factory=utcnow)


class AuthToken(SQLModel, table=True):
    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)


class Course(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    name: str  # e.g. "STAT 350"
    subject: str = ""  # e.g. "Statistics"
    unit: str = ""  # e.g. "Hypothesis testing"
    exam_name: str = ""
    exam_date: Optional[date] = None
    hours_per_day: float = 1.0
    created_at: datetime = Field(default_factory=utcnow)
