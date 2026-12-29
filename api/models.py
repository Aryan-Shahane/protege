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
    map_confirmed: bool = False
    mode: str = "class"  # class (for a class you're taking) | self (learning on your own)
    created_at: datetime = Field(default_factory=utcnow)


# F2 · Uploaded course materials

class Material(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    filename: str
    kind: str  # pdf | text | image | paste | sample
    role: str = "slides"  # slides | exam (a past exam, practice test or quiz)
    status: str = "ready"  # ready | needs_ocr | empty
    stored_path: str = ""
    pages_json: str = "[]"  # JSON list of page texts
    page_count: int = 0
    created_at: datetime = Field(default_factory=utcnow)


class PastQuestion(SQLModel, table=True):
    """One question from an uploaded past exam, practice test or quiz."""
    id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    material_id: int = Field(foreign_key="material.id", index=True)
    position: int = 0
    section: str = ""
    number: str = ""  # as printed, e.g. "5" or "2(c)"
    page: int = 1
    text: str
    options_json: str = "[]"  # answer choices, if multiple choice
    answer: str = ""  # from an answer key, when the file has one
    concept_id: Optional[int] = Field(default=None, index=True)


# F3 · Concept map

class Concept(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    key: str  # stable slug, e.g. "p-values"
    name: str
    summary: str = ""
    group_index: int = 0
    group_label: str = ""
    position: int = 0
    pack_key: str = ""  # set when the concept comes from a curated course pack
    keywords: str = ""  # comma-separated, used by the generic rubric
    source_material_id: Optional[int] = Field(default=None, foreign_key="material.id")
    source_page: Optional[int] = None
    source_quote: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class Prereq(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    requires_id: int = Field(foreign_key="concept.id")


# F5 · Teaching sessions with Sam

class TeachSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    kind: str = "teach"  # teach | recheck | retry
    status: str = "active"  # active | ended
    state_json: str = "{}"  # Sam's progress through the questions
    started_at: datetime = Field(default_factory=utcnow)
    ended_at: Optional[datetime] = None


class Message(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="teachsession.id", index=True)
    role: str  # sam | student | hint
    text: str
    target: str = ""  # which question this message belongs to
    created_at: datetime = Field(default_factory=utcnow)


# F6 · Evaluator results, one row per dimension per session

class Evaluation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="teachsession.id", index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    dimension: str  # C | A | R | T
    mark: str  # shown | partial | not_yet
    confidence: str  # high | medium | low
    rationale: str = ""
    evidence: str = ""  # the student's own words
    rubric_version: str = ""
    superseded: bool = False  # replaced after a challenge
    created_at: datetime = Field(default_factory=utcnow)


# F7 · Misconceptions found in a student's explanations

class Misconception(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    key: str
    label: str
    status: str = "open"  # open | fixed
    evidence: str = ""
    first_session_id: int = Field(foreign_key="teachsession.id")
    fixed_session_id: Optional[int] = None
    updated_at: datetime = Field(default_factory=utcnow)


# F9 · Retention rechecks, scheduled a week after a concept is shown

class Recheck(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    due_at: datetime
    done_at: Optional[datetime] = None
    session_id: Optional[int] = None
    passed: Optional[bool] = None
    created_at: datetime = Field(default_factory=utcnow)


# F11 · A student disputes one dimension's result

class Challenge(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    session_id: int = Field(foreign_key="teachsession.id", index=True)
    evaluation_id: int = Field(foreign_key="evaluation.id")
    dimension: str
    reason: str
    quote: str = ""
    status: str = "under_review"  # under_review | upheld | changed
    old_mark: str = ""
    new_mark: str = ""
    note: str = ""
    human_review: bool = False  # sampled for a person on the team to check
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: Optional[datetime] = None


# Classroom · the names you give your AI students

class ClassStudent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    key: str  # sam | juno | rafa | wren
    name: str


# Professor mode · lectures you sit in on, and quizzes and unit tests

class Lecture(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    script_json: str = "[]"  # [{speaker, kind, text}]
    asked_json: str = "[]"  # your questions and the professor's answers
    created_at: datetime = Field(default_factory=utcnow)


class QuizAttempt(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    kind: str = "quiz"  # quiz | test
    title: str = ""
    concept_id: Optional[int] = None
    questions_json: str = "[]"  # includes the answers: never sent before submitting
    result_json: str = "{}"
    score: Optional[int] = None
    created_at: datetime = Field(default_factory=utcnow)


# Study tools · the class's practice exam scores

class PracticeExam(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    course_id: int = Field(foreign_key="course.id", index=True)
    score: int
    created_at: datetime = Field(default_factory=utcnow)
