"""F11 · Challenge a result. Retries need no endpoint: they're just another session."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, func, select

from ai import get_ai
from auth import current_user
from context import concept_context
from db import get_session
from mastery import DIMENSIONS
from models import Challenge, Concept, Evaluation, Message, TeachSession, User, utcnow

router = APIRouter(prefix="/api", tags=["challenges"])

HUMAN_REVIEW_EVERY = 5  # every 5th challenge is also sampled for a person to check


class ChallengeIn(BaseModel):
    dimension: str = PField(pattern="^[CART]$")
    reason: str = PField(min_length=10, max_length=2000)
    quote: str = PField(default="", max_length=1000)


def challenge_status(db: Session, session_id: int) -> dict:
    rows = db.exec(select(Challenge).where(Challenge.session_id == session_id).order_by(Challenge.id)).all()
    return {
        c.dimension: {"status": c.status, "note": c.note, "old_mark": c.old_mark, "new_mark": c.new_mark, "human_review": c.human_review}
        for c in rows
    }


@router.post("/sessions/{session_id}/challenges")
def create_challenge(session_id: int, body: ChallengeIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = db.get(TeachSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found.")
    ev = db.exec(
        select(Evaluation).where(
            Evaluation.session_id == s.id, Evaluation.dimension == body.dimension, Evaluation.superseded == False  # noqa: E712
        )
    ).first()
    if not ev:
        raise HTTPException(409, "This session hasn't been scored yet.")
    if db.exec(select(Challenge).where(Challenge.session_id == s.id, Challenge.dimension == body.dimension)).first():
        raise HTTPException(409, "You've already challenged this result.")
    if ev.mark == "shown":
        raise HTTPException(422, "This result is already Shown.")

    total = db.exec(select(func.count()).select_from(Challenge)).one()
    ch = Challenge(
        user_id=user.id,
        session_id=s.id,
        evaluation_id=ev.id,
        dimension=body.dimension,
        reason=body.reason.strip(),
        quote=body.quote.strip(),
        old_mark=ev.mark,
        human_review=(total + 1) % HUMAN_REVIEW_EVERY == 0,
    )

    # The second check runs now with the mock; with a real model it would be queued.
    concept = db.get(Concept, s.concept_id)
    msgs = db.exec(select(Message).where(Message.session_id == s.id).order_by(Message.id)).all()
    check = get_ai().second_check(
        concept_context(db, concept, s.kind),
        [{"role": m.role, "text": m.text, "target": m.target} for m in msgs],
        body.dimension,
        ev.mark,
    )
    ch.status, ch.new_mark, ch.note, ch.resolved_at = check["outcome"], check["mark"], check["note"], utcnow()
    if check["outcome"] == "changed":
        r = check["result"]
        ev.superseded = True
        db.add(ev)
        db.add(
            Evaluation(
                session_id=s.id,
                user_id=s.user_id,
                concept_id=s.concept_id,
                dimension=body.dimension,
                mark=r["mark"],
                confidence=r["confidence"],
                rationale=r["rationale"],
                evidence=r["evidence"],
                rubric_version=ev.rubric_version + "+second-check",
                created_at=ev.created_at,  # keeps its place in the history; a newer session still wins
            )
        )
    db.add(ch)
    db.commit()
    return {"dimension": body.dimension, **challenge_status(db, s.id)[body.dimension]}
