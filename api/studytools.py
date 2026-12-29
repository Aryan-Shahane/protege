"""Study tools: a calendar with reminders, progress and achievements, exam
week with a class practice exam, and the numbers behind the share card.

Everything here reads what the app already records (sessions, evaluations,
rechecks, misconceptions). The only new table is PracticeExam.
"""
import json
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import get_session
from mastery import DIMENSION_NAMES, concept_map
from models import Concept, Course, Misconception, PracticeExam, Recheck, TeachSession, User, utcnow

router = APIRouter(prefix="/api", tags=["study tools"])

EXAM_WEEK_DAYS = 7
FORGET_AFTER_DAYS = 7
QUESTION_FOR = {"C": "define", "A": "apply", "R": "whatif", "T": "transfer"}
STUDENT_FOR = {"C": "sam", "A": "juno", "R": "rafa", "T": "wren"}


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _ended_sessions(db: Session, user_id: int, course_id: int) -> list[TeachSession]:
    return db.exec(
        select(TeachSession)
        .where(TeachSession.user_id == user_id, TeachSession.course_id == course_id, TeachSession.status == "ended")
        .order_by(TeachSession.ended_at)
    ).all()


# ------------------------------------------------------------------ calendar

def calendar_events(db: Session, user: User, course: Course) -> list[dict]:
    names = {c.id: c.name for c in db.exec(select(Concept).where(Concept.course_id == course.id)).all()}
    events = []
    for s in _ended_sessions(db, user.id, course.id):
        events.append({
            "date": _day(s.ended_at).isoformat(),
            "kind": "taught",
            "title": f"{'Reviewed' if s.kind == 'recheck' else 'Taught'} {names.get(s.concept_id, '')}",
            "concept_id": s.concept_id,
            "session_id": s.id,
        })
    for r in db.exec(
        select(Recheck).where(Recheck.user_id == user.id, Recheck.course_id == course.id, Recheck.done_at == None)  # noqa: E711
    ).all():
        due = _day(r.due_at)
        name = names.get(r.concept_id, "")
        events.append({"date": due.isoformat(), "kind": "review", "title": f"Review {name} with the class", "concept_id": r.concept_id})
        events.append({
            "date": (due + timedelta(days=FORGET_AFTER_DAYS)).isoformat(),
            "kind": "forgetting",
            "title": f"Class starts forgetting {name}",
            "concept_id": r.concept_id,
        })
    if course.exam_date:
        events.append({"date": course.exam_date.isoformat(), "kind": "exam", "title": course.exam_name or "Exam", "concept_id": None})
    for day in _plan_days(db, user, course):
        for item in day["items"]:
            events.append({
                "date": day["date"],
                "kind": "plan",
                "title": f"{'Teach' if item['kind'] == 'teach' else 'Review' if item['kind'] == 'recheck' else 'Retry'} {item['concept']} · {item['minutes']} min",
                "concept_id": item["concept_id"],
            })
    return sorted(events, key=lambda e: (e["date"], e["kind"]))


def _plan_days(db: Session, user: User, course: Course) -> list[dict]:
    """The exam plan's days, when the plan allows one and there's an exam date."""
    from planner import exam_plan
    from plans import check_exam_plan

    if not course.exam_date:
        return []
    try:
        check_exam_plan(user)
    except HTTPException:
        return []
    if not db.exec(select(Concept).where(Concept.course_id == course.id)).first():
        return []
    return exam_plan(db, user, course)["days"]


@router.get("/courses/{course_id}/calendar")
def read_calendar(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    course = get_owned_course(course_id, user, db)
    return {"exam_date": course.exam_date, "exam_name": course.exam_name, "events": calendar_events(db, user, course)}


def _ics_text(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


@router.get("/courses/{course_id}/calendar.ics")
def calendar_ics(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """Reviews, the exam and the study plan as a calendar file, with a 9am
    reminder on reviews and the exam. Import it into Google, Apple or Outlook."""
    course = get_owned_course(course_id, user, db)
    stamp = utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//protege//study calendar//EN", "CALSCALE:GREGORIAN", f"X-WR-CALNAME:{_ics_text(course.name)} · protégé"]
    for n, e in enumerate(calendar_events(db, user, course)):
        if e["kind"] in ("taught", "forgetting"):
            continue  # history and warnings stay in the app
        d = date.fromisoformat(e["date"])
        lines += [
            "BEGIN:VEVENT",
            f"UID:{course.id}-{e['kind']}-{e['date']}-{n}@protege",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(d + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{_ics_text(e['title'])}",
        ]
        if e["kind"] in ("review", "exam"):
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_text(e['title'])}", "TRIGGER:PT9H", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return Response("\r\n".join(lines) + "\r\n", media_type="text/calendar", headers={"Content-Disposition": f'attachment; filename="{course.name or "course"}-study-calendar.ics"'})


# ------------------------------------------------------------------ progress and achievements

def _day(dt):
    """The local calendar day of a stored UTC time, so it matches date.today()."""
    return _aware(dt).astimezone().date()


def streak(days: set[date], today: date) -> int:
    """Days in a row with a finished class, ending today (or yesterday, so a
    streak isn't lost before you've had a chance to study today)."""
    d = today if today in days else today - timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= timedelta(days=1)
    return n


def progress_payload(db: Session, user: User, course: Course, today: date | None = None) -> dict:
    from classroom import classroom_payload
    from models import Evaluation

    today = today or date.today()
    cmap = concept_map(db, user.id, course.id)
    sessions = _ended_sessions(db, user.id, course.id)
    days = {_day(s.ended_at) for s in sessions}
    room = classroom_payload(db, user, course.id)
    shown = sum(1 for c in cmap if c["status"] == "shown")
    checks = sum(1 for c in cmap for d in "CART" if c["dims"][d] == "shown")

    # Per-session facts for achievements.
    full_house, debate_won, first_at = None, None, None
    by_session = {}
    for e in db.exec(select(Evaluation).where(Evaluation.user_id == user.id, Evaluation.superseded == False)).all():  # noqa: E712
        by_session.setdefault(e.session_id, []).append(e.mark)
    for s in sessions:
        when = _day(s.ended_at).isoformat()
        first_at = first_at or when
        marks = by_session.get(s.id, [])
        if full_house is None and len(marks) == 4 and all(m == "shown" for m in marks):
            full_house = when
        if debate_won is None and json.loads(s.state_json or "{}").get("debate_result") == "won":
            debate_won = when
    fixed = db.exec(
        select(Misconception).where(Misconception.user_id == user.id, Misconception.course_id == course.id, Misconception.status == "fixed")
    ).first()
    on_time = next(
        (
            r for r in db.exec(select(Recheck).where(Recheck.user_id == user.id, Recheck.course_id == course.id, Recheck.passed == True)).all()  # noqa: E712
            if r.done_at and _aware(r.done_at) <= _aware(r.due_at) + timedelta(days=2)
        ),
        None,
    )
    best_exam = max((p.score for p in db.exec(select(PracticeExam).where(PracticeExam.user_id == user.id, PracticeExam.course_id == course.id)).all()), default=None)
    run = streak(days, today)

    def a(key, title, desc, unlocked, when=None, goal=None):
        return {"key": key, "title": title, "description": desc, "unlocked": bool(unlocked), "when": when if unlocked else None, "goal": goal}

    total = len(cmap) or 1
    achievements = [
        a("first-class", "First class", "Finish your first class.", sessions, first_at),
        a("full-house", "Full house", "All four students get it in one class.", full_house, full_house),
        a("fixed-it", "Fixed it", "Correct a mix-up the class picked up.", fixed, _day(fixed.updated_at).isoformat() if fixed else None),
        a("settled-it", "Settled it", "Win a debate between classmates with a reason.", debate_won, debate_won),
        a("on-time", "Right on time", "Pass a review within two days of it being due.", on_time, _day(on_time.done_at).isoformat() if on_time else None),
        a("streak-3", "Three in a row", "Teach a class three days in a row.", run >= 3, today.isoformat(), goal=f"{min(run, 3)}/3 days"),
        a("halfway", "Halfway there", "The class understands half the map.", shown * 2 >= total and shown > 0, goal=f"{shown}/{-(-total // 2)} concepts"),
        a("star-student", "Star student", "Any student reaches an A-.", any(st["grade_index"] >= 8 for st in room["students"])),
        a("sharp-class", "Sharp class", "Class average reaches B-.", room["grade_index"] >= 5, goal=f"Now {room['grade']}"),
        a("exam-ready", "Exam ready", "Your class scores 80% on a practice exam.", best_exam is not None and best_exam >= 80, goal=f"Best {best_exam}%" if best_exam is not None else None),
        a("whole-map", "Whole map", "The class understands every concept.", shown == len(cmap) and cmap, goal=f"{shown}/{len(cmap)} concepts"),
    ]
    return {
        "total": len(cmap),
        "shown": shown,
        "percent": round(100 * checks / (4 * total)) if cmap else 0,
        "checks": checks,
        "max_checks": 4 * len(cmap),
        "streak": run,
        "classes": len(sessions),
        "grade": room["grade"],
        "students": [{"key": st["key"], "name": st["name"], "color": st["color"], "grade": st["grade"]} for st in room["students"]],
        "checklist": [{"id": c["id"], "name": c["name"], "status": c["status"], "dims": c["dims"]} for c in cmap],
        "achievements": achievements,
        "unlocked": sum(1 for x in achievements if x["unlocked"]),
    }


@router.get("/courses/{course_id}/progress")
def read_progress(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    course = get_owned_course(course_id, user, db)
    return {"course": course.name, **progress_payload(db, user, course)}


# ------------------------------------------------------------------ exam week and the class practice exam

def practice_exam(db: Session, user: User, course: Course) -> dict:
    """Your class sits a practice exam on everything you've taught them.
    Each student answers the questions about their dimension from what they
    remember of your explanations, so wrong answers point at gaps in your teaching."""
    from classroom import _latest_evals, classroom_payload, roster
    from context import concept_context

    cmap = [c for c in concept_map(db, user.id, course.id) if c["status"] != "locked"]
    if not cmap:
        raise HTTPException(409, "Build your concept map first.")
    names = {r["key"]: r["name"] for r in roster(db, user.id)}
    evals = _latest_evals(db, user.id, [c["id"] for c in cmap])
    forgetting = {f["concept_id"] for f in classroom_payload(db, user, course.id)["fuzzy"] if f["forgetting"]}
    items, points = [], 0.0
    for c in cmap:
        qs = {q[0]: q[2] for q in concept_context(db, db.get(Concept, c["id"]))["questions"]}
        for d, qkey in QUESTION_FOR.items():
            mark = c["dims"][d]
            if c["id"] in forgetting and mark == "shown":
                mark = "partial"  # they're forgetting it
            e = evals.get((c["id"], d))
            result = {"shown": "right", "partial": "half"}.get(mark, "wrong")
            points += {"right": 1, "half": 0.5}.get(result, 0)
            answer = e.evidence if e and result != "wrong" else "We never really covered that one…"
            items.append({
                "concept_id": c["id"],
                "concept": c["name"],
                "dimension": d,
                "dimension_name": DIMENSION_NAMES[d],
                "student": STUDENT_FOR[d],
                "student_name": names[STUDENT_FOR[d]],
                "question": qs.get(qkey, f"Explain {c['name']}."),
                "answer": answer,
                "result": result,
            })
    score = round(100 * points / len(items))
    db.add(PracticeExam(user_id=user.id, course_id=course.id, score=score))
    db.commit()
    weak = {}
    for it in items:
        if it["result"] != "right":
            weak.setdefault(it["concept_id"], {"concept_id": it["concept_id"], "concept": it["concept"], "missed": []})["missed"].append(it["dimension_name"])
    return {"score": score, "items": items, "weak": list(weak.values()), "questions": len(items)}


def exam_week(db: Session, user: User, course: Course, today: date | None = None) -> dict:
    today = today or date.today()
    days_left = (course.exam_date - today).days if course.exam_date else None
    exams = db.exec(
        select(PracticeExam).where(PracticeExam.user_id == user.id, PracticeExam.course_id == course.id).order_by(PracticeExam.created_at)
    ).all()
    plan = _plan_days(db, user, course)
    return {
        "exam_name": course.exam_name or "Exam",
        "exam_date": course.exam_date,
        "days_left": days_left,
        "active": days_left is not None and 0 <= days_left <= EXAM_WEEK_DAYS,
        "today": plan[0]["items"] if plan and plan[0]["date"] == today.isoformat() else [],
        "plan_locked": bool(course.exam_date) and not plan and bool(db.exec(select(Concept).where(Concept.course_id == course.id)).first()),
        "practice": [{"score": p.score, "at": p.created_at} for p in exams[-5:]],
    }


@router.get("/courses/{course_id}/exam-week")
def read_exam_week(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    return exam_week(db, user, get_owned_course(course_id, user, db))


@router.post("/courses/{course_id}/practice-exam")
def take_practice_exam(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    return practice_exam(db, user, get_owned_course(course_id, user, db))
