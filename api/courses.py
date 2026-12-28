"""F1 · Course workspaces. Each student can have several courses."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from auth import current_user
from db import get_session
from models import Course, User

router = APIRouter(prefix="/api/courses", tags=["courses"])


class CourseIn(BaseModel):
    name: str = PField(min_length=1, max_length=80)
    subject: str = ""
    unit: str = ""
    mode: str = PField(default="class", pattern="^(class|self)$")
    exam_name: str = ""
    exam_date: Optional[date] = None
    hours_per_day: float = PField(default=1.0, ge=0.25, le=12)


class CoursePatch(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    unit: Optional[str] = None
    exam_name: Optional[str] = None
    exam_date: Optional[date] = None
    hours_per_day: Optional[float] = PField(default=None, ge=0.25, le=12)


def get_owned_course(course_id: int, user: User, session: Session) -> Course:
    course = session.get(Course, course_id)
    if not course or course.user_id != user.id:
        raise HTTPException(404, "Course not found.")
    return course


@router.get("")
def list_courses(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return session.exec(select(Course).where(Course.user_id == user.id).order_by(Course.created_at)).all()


@router.post("")
def create_course(body: CourseIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    from plans import check_new_course

    check_new_course(session, user)
    course = Course(user_id=user.id, **body.model_dump())
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


@router.get("/{course_id}")
def read_course(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return get_owned_course(course_id, user, session)


@router.patch("/{course_id}")
def update_course(
    course_id: int, body: CoursePatch, user: User = Depends(current_user), session: Session = Depends(get_session)
):
    course = get_owned_course(course_id, user, session)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(course, key, value)
    session.add(course)
    session.commit()
    session.refresh(course)
    return course
