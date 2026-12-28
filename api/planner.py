"""F8 · Adaptive next step, F9 · retention rechecks, F10 · exam plan."""
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import get_session
from mastery import DIMENSION_NAMES, concept_map, is_explained
from models import Concept, Course, Misconception, Recheck, TeachSession, User, utcnow

router = APIRouter(prefix="/api", tags=["planning"])

RECHECK_AFTER = timedelta(days=7)
RETAINED_RECHECK_AFTER = timedelta(days=21)
MINUTES = {"teach": 15, "retry": 10, "recheck": 5}

_DIM_STEP = {
    "C": ("Say it again, more precisely", "Explain it to the class from scratch, and cover the parts the evaluator flagged."),
    "A": ("Try a fresh example", "Use the idea on a new, concrete case from start to finish."),
    "R": ("Predict what changes, and why", "Rafa will change one thing and ask what happens. Commit to an answer and explain it."),
    "T": ("Take it somewhere new", "Explain it using a context from outside the course: your job, a sport, the news."),
}


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ F9

def due_rechecks(db: Session, user_id: int, course_id: int) -> list[Recheck]:
    now = utcnow()
    rows = db.exec(
        select(Recheck).where(Recheck.user_id == user_id, Recheck.course_id == course_id, Recheck.done_at == None)  # noqa: E711
    ).all()
    return [r for r in rows if _aware(r.due_at) <= now]


def after_evaluation(db: Session, s: TeachSession, marks: dict) -> None:
    """Schedule or complete rechecks once a session has been scored."""
    pending = db.exec(
        select(Recheck).where(Recheck.user_id == s.user_id, Recheck.concept_id == s.concept_id, Recheck.done_at == None)  # noqa: E711
    ).first()
    explained = marks.get("C") == "shown" and marks.get("A") == "shown"
    if s.kind == "recheck" and pending:
        pending.done_at = utcnow()
        pending.session_id = s.id
        pending.passed = explained
        db.add(pending)
        if explained:  # it stuck: check again later
            db.add(Recheck(user_id=s.user_id, course_id=s.course_id, concept_id=s.concept_id, due_at=utcnow() + RETAINED_RECHECK_AFTER))
    elif explained and not pending:
        db.add(Recheck(user_id=s.user_id, course_id=s.course_id, concept_id=s.concept_id, due_at=utcnow() + RECHECK_AFTER))
    db.commit()


def retained_count(db: Session, user_id: int, course_id: int) -> int:
    rows = db.exec(
        select(Recheck.concept_id).where(Recheck.user_id == user_id, Recheck.course_id == course_id, Recheck.passed == True)  # noqa: E712
    ).all()
    return len(set(rows))


# ------------------------------------------------------------------ F8

def next_step(db: Session, user: User, course: Course, session: TeachSession | None = None) -> dict | None:
    """What to do next: fix a misconception, shore up a dimension, recheck, or move on."""
    cmap = concept_map(db, user.id, course.id)
    by_id = {c["id"]: c for c in cmap}

    if session:
        c = by_id.get(session.concept_id)
        if c:
            open_m = db.exec(
                select(Misconception).where(
                    Misconception.user_id == user.id, Misconception.concept_id == c["id"], Misconception.status == "open"
                )
            ).first()
            if open_m:
                return {
                    "kind": "retry",
                    "targets": "a misconception",
                    "title": f"Untangle \u201c{open_m.label}\u201d",
                    "body": f"Teach {c['name']} again and say why that idea doesn't hold. Retry anytime, no penalty.",
                    "cta": "Retry",
                    "href": f"/c/:course/teach?concept={c['id']}&kind=retry",
                }
            for d in ["C", "A", "R", "T"]:
                if c["dims"][d] != "shown":
                    title, body = _DIM_STEP[d]
                    return {
                        "kind": "retry",
                        "targets": DIMENSION_NAMES[d],
                        "title": title,
                        "body": body,
                        "cta": "Start",
                        "href": f"/c/:course/teach?concept={c['id']}&kind=retry",
                    }

    from plans import is_paid

    due = due_rechecks(db, user.id, course.id) if is_paid(user) else []
    if due and due[0].concept_id in by_id:
        c = by_id[due[0].concept_id]
        return {
            "kind": "recheck",
            "targets": "Retention",
            "title": f"Recheck {c['name']}",
            "body": "A week since you showed it. A 3-minute check that it stuck.",
            "cta": "Do the recheck",
            "href": f"/c/:course/teach?concept={c['id']}&kind=recheck",
        }

    nxt = next((c for c in cmap if c.get("up_next")), None)
    if nxt:
        unlocks = [c["name"] for c in cmap if nxt["id"] in c["prereq_ids"]]
        return {
            "kind": "teach",
            "targets": "",
            "title": nxt["name"],
            "body": f"Next on your map.{' Unlocks ' + ', '.join(unlocks[:2]) + '.' if unlocks else ''}",
            "cta": "Teach the class",
            "href": f"/c/:course/teach?concept={nxt['id']}",
        }
    if cmap:
        return {
            "kind": "done",
            "targets": "",
            "title": "Everything on your map is shown",
            "body": "Keep it fresh with rechecks before the exam.",
            "cta": "See exam plan",
            "href": "/c/:course/exam",
        }
    return None


@router.get("/courses/{course_id}/next")
def course_next(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    course = get_owned_course(course_id, user, db)
    from plans import is_paid

    due = due_rechecks(db, user.id, course.id) if is_paid(user) else []
    names = {c.id: c.name for c in db.exec(select(Concept).where(Concept.course_id == course.id)).all()}
    rechecks = []
    for r in due:
        days = (utcnow() - _aware(r.due_at)).days + 7
        rechecks.append({"concept_id": r.concept_id, "concept": names.get(r.concept_id, ""), "days_since": days})
    return {
        "next": next_step(db, user, course),
        "rechecks_due": rechecks,
        "retained": retained_count(db, user.id, course.id),
    }


# ------------------------------------------------------------------ F10

def exam_plan(db: Session, user: User, course: Course, today: date | None = None) -> dict:
    today = today or date.today()
    cmap = concept_map(db, user.id, course.id)
    due_ids = {r.concept_id for r in due_rechecks(db, user.id, course.id)}

    tasks, polish = [], []
    for c in cmap:  # concept_map is already in prerequisite order
        if c["id"] in due_ids:
            tasks.append({"concept_id": c["id"], "concept": c["name"], "kind": "recheck"})
        weak = [DIMENSION_NAMES[d] for d in "CART" if c["dims"][d] != "shown"]
        if c["status"] == "shown":
            # Explained, but Reasoning or Transfer still weak: a short retry once new material is covered.
            if weak:
                polish.append({"concept_id": c["id"], "concept": c["name"], "kind": "retry", "focus": weak[:2]})
            continue
        kind = "retry" if c["status"] == "in_progress" else "teach"
        tasks.append({"concept_id": c["id"], "concept": c["name"], "kind": kind, "focus": weak[:2]})
    tasks += polish
    for t in tasks:
        t["minutes"] = MINUTES[t["kind"]]

    days_left = (course.exam_date - today).days if course.exam_date else None
    n_days = max(1, min(days_left, 21)) if days_left and days_left > 0 else 7
    capacity = max(10, int(course.hours_per_day * 60))

    days, queue = [], list(tasks)
    for i in range(n_days):
        day_items, used = [], 0
        while queue and used + queue[0]["minutes"] <= capacity:
            item = queue.pop(0)
            used += item["minutes"]
            day_items.append(item)
        days.append({"date": (today + timedelta(days=i)).isoformat(), "items": day_items, "minutes": used})
        if not queue:
            break

    shown = sum(1 for c in cmap if c["status"] == "shown")
    return {
        "exam_name": course.exam_name,
        "exam_date": course.exam_date,
        "days_left": days_left,
        "hours_per_day": course.hours_per_day,
        "total": len(cmap),
        "shown": shown,
        "total_minutes": sum(t["minutes"] for t in tasks),
        "fits": not queue,
        "unscheduled": queue,
        "days": days,
        "concepts": [{"id": c["id"], "name": c["name"], "status": c["status"], "dims": c["dims"]} for c in cmap],
    }


@router.get("/courses/{course_id}/exam-plan")
def read_exam_plan(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    course = get_owned_course(course_id, user, db)
    from plans import check_exam_plan

    check_exam_plan(user)
    if not db.exec(select(Concept).where(Concept.course_id == course.id)).first():
        raise HTTPException(409, "Build your concept map first.")
    return exam_plan(db, user, course)
