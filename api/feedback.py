"""F6 · Evaluator feedback and F7 · misconception tracking."""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ai import get_ai
from auth import current_user
from context import concept_context
from courses import get_owned_course
from db import get_session
from mastery import DIMENSION_NAMES, DIMENSIONS
from challenges import challenge_status
from models import Concept, Evaluation, Message, Misconception, Recheck, TeachSession, User, utcnow

router = APIRouter(prefix="/api", tags=["feedback"])

_MARK_ORDER = {"shown": 0, "partial": 1, "not_yet": 2}


def run_evaluation(db: Session, s: TeachSession) -> None:
    """Score a finished session and update misconceptions. Safe to call twice."""
    if db.exec(select(Evaluation).where(Evaluation.session_id == s.id)).first():
        return
    concept = db.get(Concept, s.concept_id)
    ctx = concept_context(db, concept, s.kind)
    msgs = db.exec(select(Message).where(Message.session_id == s.id).order_by(Message.id)).all()
    result = get_ai().evaluate(ctx, [{"role": m.role, "text": m.text, "target": m.target} for m in msgs])

    for d in DIMENSIONS:
        r = result["dims"][d]
        db.add(
            Evaluation(
                session_id=s.id,
                user_id=s.user_id,
                concept_id=concept.id,
                dimension=d,
                mark=r["mark"],
                confidence=r["confidence"],
                rationale=r["rationale"],
                evidence=r["evidence"],
                rubric_version=result["rubric_version"],
            )
        )

    existing = {
        m.key: m
        for m in db.exec(select(Misconception).where(Misconception.user_id == s.user_id, Misconception.concept_id == concept.id)).all()
    }
    found = {f["key"]: f for f in result["misconceptions"]}
    # Siding with the wrong classmate in a debate teaches the class that mix-up.
    st = json.loads(s.state_json or "{}")
    if st.get("debate_result") == "lost" and st.get("debate", {}).get("key") not in found:
        d = st["debate"]
        found[d["key"]] = {"key": d["key"], "label": d["label"], "evidence": st.get("debate_answer", "")}
    for key, f in found.items():
        m = existing.get(key)
        if m:
            m.status, m.evidence, m.fixed_session_id, m.updated_at = "open", f["evidence"], None, utcnow()
        else:
            m = Misconception(
                user_id=s.user_id,
                course_id=s.course_id,
                concept_id=concept.id,
                key=key,
                label=f["label"],
                evidence=f["evidence"],
                first_session_id=s.id,
            )
        db.add(m)
    # A misconception counts as fixed once a later explanation is clear of it and the idea is shown.
    understood = result["dims"]["C"]["mark"] == "shown" and result["dims"]["R"]["mark"] != "not_yet"
    for key, m in existing.items():
        if m.status == "open" and key not in found and m.first_session_id != s.id and understood:
            m.status, m.fixed_session_id, m.updated_at = "fixed", s.id, utcnow()
            db.add(m)
    # A mix-up the class read back from its notes, and you corrected, is fixed too,
    # even when it came from a concept this one builds on.
    settled = st.get("settled") or []
    for key in filter(None, settled):
        for m in db.exec(
            select(Misconception).where(Misconception.user_id == s.user_id, Misconception.key == key, Misconception.status == "open")
        ).all():
            if key in found and m.concept_id == concept.id:
                continue  # you repeated it again later in the same class
            m.status, m.fixed_session_id, m.updated_at = "fixed", s.id, utcnow()
            db.add(m)
    db.commit()

    from planner import after_evaluation

    after_evaluation(db, s, {d: result["dims"][d]["mark"] for d in DIMENSIONS})


def _next(db: Session, s: TeachSession, user: User | None):
    if not user:
        return None
    from models import Course
    from planner import next_step

    return next_step(db, user, db.get(Course, s.course_id), s)


def _recheck_due(db: Session, s: TeachSession):
    r = db.exec(
        select(Recheck).where(Recheck.user_id == s.user_id, Recheck.concept_id == s.concept_id, Recheck.done_at == None)  # noqa: E711
    ).first()
    return r.due_at if r else None


def feedback_payload(db: Session, s: TeachSession, user: User | None = None) -> dict:
    concept = db.get(Concept, s.concept_id)
    evals = db.exec(
        select(Evaluation).where(Evaluation.session_id == s.id, Evaluation.superseded == False)  # noqa: E712
    ).all()
    dims = sorted(
        (
            {
                "key": e.dimension,
                "name": DIMENSION_NAMES[e.dimension],
                "mark": e.mark,
                "confidence": e.confidence,
                "rationale": e.rationale,
                "evidence": e.evidence,
            }
            for e in evals
        ),
        key=lambda d: (_MARK_ORDER[d["mark"]], DIMENSIONS.index(d["key"])),
    )
    sessions_on_concept = db.exec(
        select(TeachSession.id)
        .where(TeachSession.user_id == s.user_id, TeachSession.concept_id == concept.id)
        .order_by(TeachSession.started_at)
    ).all()
    miscs = db.exec(
        select(Misconception).where(Misconception.user_id == s.user_id, Misconception.concept_id == concept.id)
    ).all()
    return {
        "session_id": s.id,
        "course_id": s.course_id,
        "kind": s.kind,
        "ended_at": s.ended_at,
        "number": sessions_on_concept.index(s.id) + 1 if s.id in sessions_on_concept else 1,
        "concept": {"id": concept.id, "name": concept.name},
        "marks": {d["key"]: d["mark"] for d in dims},
        "dimensions": dims,
        "shown": sum(1 for d in dims if d["mark"] == "shown"),
        "misconceptions": [
            {"key": m.key, "label": m.label, "status": m.status, "evidence": m.evidence}
            for m in sorted(miscs, key=lambda m: (m.status != "fixed", m.id))
        ],
        "rubric_version": evals[0].rubric_version if evals else "",
        "next": _next(db, s, user),
        "challenges": challenge_status(db, s.id),
        "recheck_due": _recheck_due(db, s),
    }


@router.get("/sessions/{session_id}/feedback")
def session_feedback(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = db.get(TeachSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found.")
    if s.status != "ended":
        raise HTTPException(409, "End the session to see feedback.")
    run_evaluation(db, s)
    return feedback_payload(db, s, user)


@router.get("/courses/{course_id}/feedback/latest")
def latest_feedback(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    get_owned_course(course_id, user, db)
    s = db.exec(
        select(TeachSession)
        .where(TeachSession.user_id == user.id, TeachSession.course_id == course_id, TeachSession.status == "ended")
        .order_by(TeachSession.ended_at.desc())
    ).first()
    return {"session_id": s.id if s else None}


@router.get("/courses/{course_id}/misconceptions")
def course_misconceptions(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    get_owned_course(course_id, user, db)
    rows = db.exec(select(Misconception).where(Misconception.user_id == user.id, Misconception.course_id == course_id)).all()
    names = {c.id: c.name for c in db.exec(select(Concept).where(Concept.course_id == course_id)).all()}
    return [
        {"key": m.key, "label": m.label, "status": m.status, "concept_id": m.concept_id, "concept": names.get(m.concept_id, "")}
        for m in rows
    ]
