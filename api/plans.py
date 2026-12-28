"""F12 · Free and paid plans (pricing still to be validated).

Free: 1 course, a few teaching sessions a week, the concept map and feedback.
Paid: unlimited courses and sessions, the exam plan and retention rechecks.

Checkout is a test-mode switch until a payment provider is connected. The app
never handles card details; real checkout will be the provider's hosted page.
"""
import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, func, select

from auth import current_user, public_user
from db import get_session
from models import Course, TeachSession, User

router = APIRouter(prefix="/api/plans", tags=["plans"])

FREE_COURSES = 1
FREE_SESSIONS_PER_WEEK = int(os.environ.get("PROTEGE_FREE_SESSIONS", "5"))


def limits_on() -> bool:
    return os.environ.get("PROTEGE_PLAN_LIMITS", "on") != "off"


def is_paid(user: User) -> bool:
    return user.plan in ("monthly", "exam_pass") or not limits_on()


def _week_start() -> datetime:
    now = datetime.now(timezone.utc)
    return (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def sessions_this_week(db: Session, user: User) -> int:
    start = _week_start()
    return db.exec(
        select(func.count())
        .select_from(TeachSession)
        .where(TeachSession.user_id == user.id, TeachSession.kind != "recheck", TeachSession.started_at >= start)
    ).one()


def plan_limit(message: str, feature: str):
    return HTTPException(402, {"message": message, "code": "plan_limit", "feature": feature})


def check_new_course(db: Session, user: User) -> None:
    if is_paid(user):
        return
    n = db.exec(select(func.count()).select_from(Course).where(Course.user_id == user.id)).one()
    if n >= FREE_COURSES:
        raise plan_limit("The free plan includes one course. Upgrade for unlimited courses.", "courses")


def check_new_session(db: Session, user: User, kind: str) -> None:
    if is_paid(user):
        return
    if kind == "recheck":
        raise plan_limit("Retention rechecks are part of the paid plan.", "rechecks")
    if sessions_this_week(db, user) >= FREE_SESSIONS_PER_WEEK:
        raise plan_limit(f"You've used your {FREE_SESSIONS_PER_WEEK} free sessions this week. They reset on Monday.", "sessions")


def check_exam_plan(user: User) -> None:
    if not is_paid(user):
        raise plan_limit("The exam plan is part of the paid plan.", "exam_plan")


def plan_status(db: Session, user: User) -> dict:
    used = sessions_this_week(db, user)
    return {
        "plan": user.plan,
        "paid": is_paid(user),
        "limits": limits_on(),
        "sessions_used": used,
        "sessions_limit": None if is_paid(user) else FREE_SESSIONS_PER_WEEK,
        "sessions_left": None if is_paid(user) else max(0, FREE_SESSIONS_PER_WEEK - used),
        "courses_limit": None if is_paid(user) else FREE_COURSES,
        "test_mode": True,
    }


@router.get("/me")
def my_plan(user: User = Depends(current_user), db: Session = Depends(get_session)):
    return plan_status(db, user)


class CheckoutIn(BaseModel):
    option: str = PField(pattern="^(monthly|exam_pass)$")


@router.post("/checkout")
def checkout(body: CheckoutIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """Test mode: switches the plan with no payment. Replace with the provider's hosted checkout."""
    user.plan = body.option
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user": public_user(user), **plan_status(db, user)}


@router.post("/cancel")
def cancel(user: User = Depends(current_user), db: Session = Depends(get_session)):
    user.plan = "free"
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user": public_user(user), **plan_status(db, user)}
