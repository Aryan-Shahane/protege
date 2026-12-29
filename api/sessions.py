"""F4 · Concept explanations and F5 · teaching sessions with Sam."""
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from ai import get_ai
from auth import current_user
from concepts import owned_concept
from context import concept_context, for_session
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
    from classroom import student_for
    from mock_ai import asked

    i, done, seen = state.get("i"), state.get("done", False), asked(state)
    out = []
    for n, (key, label, _) in enumerate(ctx["questions"]):
        status = "current" if n == i and not done else "done" if done or n in seen else "todo"
        out.append({"key": key, "label": label, "status": status, "student": student_for(key)})
    return out


def _hands(ctx: dict, state: dict) -> list[dict]:
    """Students with a question still to ask, when nobody has the floor."""
    from classroom import student_for
    from mock_ai import asked

    if state.get("done") or state.get("i") is not None:
        return []
    seen, out = asked(state), {}
    for n, (key, _, _) in enumerate(ctx["questions"]):
        st = student_for(key)
        if n not in seen and st not in out:
            out[st] = {"student": st, "question": key}
    return list(out.values())


def _speaker(m: Message) -> str | None:
    """Which classmate said a message (None for the teacher and hints)."""
    from classroom import student_for

    if m.role != "sam":
        return None
    return student_for(m.target) if m.target else "class"


def _names(db: Session, user_id: int) -> dict:
    from classroom import roster

    return {r["key"]: r["name"] for r in roster(db, user_id)}


def _board(ctx: dict, state: dict) -> dict:
    """The mix-up board: mix-ups students said out loud this class, who said
    them and whether they're cleared up, plus this concept's other common
    mix-ups to watch for."""
    from classroom import ASKER

    who = {"notes": "juno", "debate": (state.get("debate") or {}).get("claimer", "wren")}
    board = [
        {
            "key": e["key"],
            "label": e["label"],
            "source": e["source"],
            "status": e["status"],
            "student": who.get(e["source"]) or ASKER.get(e["question"], "sam"),
        }
        for e in state.get("board", [])
    ]
    pinned = {e["key"] for e in board}
    watch = [{"key": m["key"], "label": m["label"]} for m in ctx["misconceptions"] if m["key"] not in pinned]
    return {"board": board, "watch": watch}


def session_ctx(db: Session, s: TeachSession, state: dict) -> dict:
    return for_session(concept_context(db, db.get(Concept, s.concept_id), s.kind), state, _names(db, s.user_id))


def session_payload(db: Session, s: TeachSession) -> dict:
    concept = db.get(Concept, s.concept_id)
    state = json.loads(s.state_json or "{}")
    ctx = session_ctx(db, s, state)
    progress = _progress(ctx, state)
    return {
        "id": s.id,
        "course_id": s.course_id,
        "kind": s.kind,
        "status": s.status,
        "started_at": s.started_at,
        "ended_at": s.ended_at,
        "concept": {"id": concept.id, "name": concept.name, "summary": concept.summary},
        "messages": [
            {"id": m.id, "role": m.role, "text": m.text, "target": m.target, "speaker": _speaker(m)} for m in _messages(db, s.id)
        ],
        "progress": progress,
        "asked": sum(1 for p in progress if p["status"] == "done"),
        "sam_done": state.get("done", False),
        "current": progress[state["i"]]["student"] if state.get("i") is not None and not state.get("done") else None,
        "hands": _hands(ctx, state),
        "debate": {k: state["debate"][k] for k in ("claimer", "doubter")} if state.get("debate") else None,
        **_board(ctx, state),
        "source": ctx["source"],
        "links": ctx.get("links", []),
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
    from classroom import debate_for, open_mixup, recall

    ctx["recall"] = recall(db, user.id, concept)
    ctx["settle"] = open_mixup(db, user.id, concept)
    # A debate only in full classes, about a mix-up the class doesn't already have in its notes.
    ctx["debate"] = debate_for(concept, (ctx["settle"] or {}).get("key")) if body.kind != "recheck" else None
    ctx = for_session(ctx, {"settle": ctx["settle"], "debate": ctx["debate"]}, _names(db, user.id))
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
    ctx = session_ctx(db, s, state)
    i = state.get("i")
    current = "" if state.get("done") or i is None else ctx["questions"][i][0]
    db.add(Message(session_id=s.id, role="student", text=body.text.strip(), target=current))
    reply = get_ai().sam_reply(ctx, state, body.text)
    db.add(Message(session_id=s.id, role="sam", text=reply["text"], target=reply["target"]))
    s.state_json = json.dumps(reply["state"])
    db.add(s)
    db.commit()
    return session_payload(db, s)


class CallOn(BaseModel):
    student: str = PField(pattern="^(sam|juno|rafa|wren)$")


@router.post("/sessions/{session_id}/call")
def call_on(session_id: int, body: CallOn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """Call on a student with a raised hand: they ask their next question."""
    s = owned_session(session_id, user, db)
    if s.status != "active":
        raise HTTPException(409, "This session has ended.")
    state = json.loads(s.state_json or "{}")
    ctx = session_ctx(db, s, state)
    hand = next((h for h in _hands(ctx, state) if h["student"] == body.student), None)
    if not hand:
        raise HTTPException(409, "That student doesn't have a hand up.")
    idx = next(n for n, q in enumerate(ctx["questions"]) if q[0] == hand["question"])
    ctx["answers"] = {m.target: m.text for m in _messages(db, s.id) if m.role == "student" and m.target}
    reply = get_ai().sam_call(ctx, state, idx)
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
    state = json.loads(s.state_json or "{}")
    h = get_ai().hint(session_ctx(db, s, state), state)
    db.add(Message(session_id=s.id, role="hint", text=h["text"], target=h["target"]))
    db.commit()
    return session_payload(db, s)


@router.post("/sessions/{session_id}/end")
def end_session(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = owned_session(session_id, user, db)
    if s.status == "active":
        if not any(m.role == "student" for m in _messages(db, s.id)):
            raise HTTPException(422, "Explain something to the class before ending the session.")
        s.status = "ended"
        s.ended_at = utcnow()
        db.add(s)
        db.commit()
        from feedback import run_evaluation

        run_evaluation(db, s)
    return session_payload(db, s)
