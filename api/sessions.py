"""F4 · Concept explanations and F5 · teaching sessions with Sam."""
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from ai import get_ai
from auth import current_user
from concepts import owned_concept
from context import concept_context
from db import get_session
from mastery import concept_map
from models import Concept, Message, TeachSession, User, utcnow

router = APIRouter(prefix="/api", tags=["teaching"])


def owned_session(session_id: int, user: User, db: Session) -> TeachSession:
    s = db.get(TeachSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found.")
    return s


def _messages(db: Session, session_id: int) -> list[Message]:
    return db.exec(select(Message).where(Message.session_id == session_id).order_by(Message.id)).all()


def _progress(ctx: dict, state: dict) -> list[dict]:
    """Which of Sam's questions are done, current, or still to come."""
    i, done = state.get("i", 0), state.get("done", False)
    out = []
    for n, (key, label, _) in enumerate(ctx["questions"]):
        status = "done" if done or n < i else "current" if n == i else "todo"
        out.append({"key": key, "label": label, "status": status})
    return out


def session_payload(db: Session, s: TeachSession) -> dict:
    concept = db.get(Concept, s.concept_id)
    ctx = concept_context(db, concept, s.kind)
    state = json.loads(s.state_json or "{}")
    progress = _progress(ctx, state)
    return {
        "id": s.id,
        "course_id": s.course_id,
        "kind": s.kind,
        "status": s.status,
        "started_at": s.started_at,
        "ended_at": s.ended_at,
        "concept": {"id": concept.id, "name": concept.name, "summary": concept.summary},
        "messages": [{"id": m.id, "role": m.role, "text": m.text, "target": m.target} for m in _messages(db, s.id)],
        "progress": progress,
        "asked": sum(1 for p in progress if p["status"] == "done"),
        "sam_done": state.get("done", False),
        "source": ctx["source"],
    }


# ----------------------------------------------------------------- F4 page

@router.get("/concepts/{concept_id}")
def concept_detail(concept_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    concept = owned_concept(concept_id, user, db)
    ctx = concept_context(db, concept)
    entry = next(c for c in concept_map(db, user.id, concept.course_id) if c["id"] == concept.id)
    names = {c.id: c.name for c in db.exec(select(Concept).where(Concept.course_id == concept.course_id)).all()}
    sessions = db.exec(
        select(TeachSession)
        .where(TeachSession.user_id == user.id, TeachSession.concept_id == concept.id)
        .order_by(TeachSession.started_at.desc())
    ).all()
    return {
        **entry,
        "explanation": get_ai().explain(ctx),
        "prereqs": [{"id": pid, "name": names.get(pid, "")} for pid in entry["prereq_ids"]],
        "questions": [{"key": k, "label": label} for k, label, _ in ctx["questions"]],
        "sessions": [{"id": s.id, "kind": s.kind, "status": s.status, "started_at": s.started_at} for s in sessions],
    }


# ----------------------------------------------------------------- F5 Sam

class StartSession(BaseModel):
    kind: str = PField(default="teach", pattern="^(teach|recheck|retry)$")


@router.post("/concepts/{concept_id}/sessions")
def start_session(
    concept_id: int, body: StartSession = StartSession(), user: User = Depends(current_user), db: Session = Depends(get_session)
):
    concept = owned_concept(concept_id, user, db)
    entry = next(c for c in concept_map(db, user.id, concept.course_id) if c["id"] == concept.id)
    if entry["status"] == "locked":
        raise HTTPException(409, "Explain the concepts this one builds on first.")

    # Resume an unfinished session on the same concept instead of starting another.
    open_s = db.exec(
        select(TeachSession).where(
            TeachSession.user_id == user.id, TeachSession.concept_id == concept.id, TeachSession.status == "active"
        )
    ).first()
    if open_s:
        return session_payload(db, open_s)

    from plans import check_new_session

    check_new_session(db, user, body.kind)
    ctx = concept_context(db, concept, body.kind)
    opening = get_ai().sam_open(ctx)
    s = TeachSession(
        user_id=user.id, course_id=concept.course_id, concept_id=concept.id, kind=body.kind, state_json=json.dumps(opening["state"])
    )
    db.add(s)
    db.flush()
    db.add(Message(session_id=s.id, role="sam", text=opening["text"], target=opening["target"]))
    db.commit()
    db.refresh(s)
    return session_payload(db, s)


@router.get("/sessions/{session_id}")
def read_session(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    return session_payload(db, owned_session(session_id, user, db))


@router.get("/courses/{course_id}/sessions/active")
def active_session(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = db.exec(
        select(TeachSession)
        .where(TeachSession.user_id == user.id, TeachSession.course_id == course_id, TeachSession.status == "active")
        .order_by(TeachSession.started_at.desc())
    ).first()
    return session_payload(db, s) if s else None


class Answer(BaseModel):
    text: str = PField(min_length=1, max_length=4000)


@router.post("/sessions/{session_id}/messages")
def send_message(session_id: int, body: Answer, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = owned_session(session_id, user, db)
    if s.status != "active":
        raise HTTPException(409, "This session has ended.")
    state = json.loads(s.state_json or "{}")
    ctx = concept_context(db, db.get(Concept, s.concept_id), s.kind)
    current = ctx["questions"][min(state.get("i", 0), len(ctx["questions"]) - 1)][0]
    db.add(Message(session_id=s.id, role="student", text=body.text.strip(), target="" if state.get("done") else current))
    reply = get_ai().sam_reply(ctx, state, body.text)
    db.add(Message(session_id=s.id, role="sam", text=reply["text"], target=reply["target"]))
    s.state_json = json.dumps(reply["state"])
    db.add(s)
    db.commit()
    return session_payload(db, s)


@router.post("/sessions/{session_id}/hint")
def ask_hint(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = owned_session(session_id, user, db)
    if s.status != "active":
        raise HTTPException(409, "This session has ended.")
    ctx = concept_context(db, db.get(Concept, s.concept_id), s.kind)
    h = get_ai().hint(ctx, json.loads(s.state_json or "{}"))
    db.add(Message(session_id=s.id, role="hint", text=h["text"], target=h["target"]))
    db.commit()
    return session_payload(db, s)


@router.post("/sessions/{session_id}/end")
def end_session(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = owned_session(session_id, user, db)
    if s.status == "active":
        if not any(m.role == "student" for m in _messages(db, s.id)):
            raise HTTPException(422, "Explain something to Sam before ending the session.")
        s.status = "ended"
        s.ended_at = utcnow()
        db.add(s)
        db.commit()
        from feedback import run_evaluation

        run_evaluation(db, s)
    return session_payload(db, s)
