"""Where a student stands on each concept.

A concept's four dimension marks (C, A, R, T) come from its evaluations.
A concept is "explained" once Comprehension and Application are shown, and
it unlocks once every prerequisite is explained.
"""
from sqlmodel import Session, select

from models import Concept, Evaluation, Prereq

DIMENSIONS = ["C", "A", "R", "T"]
DIMENSION_NAMES = {"C": "Comprehension", "A": "Application", "R": "Reasoning", "T": "Transfer"}


def dimension_marks(session: Session, user_id: int, concept_ids: list[int]) -> dict[int, dict]:
    """Latest mark per dimension for each concept, from the evaluator."""
    marks = {cid: {d: "not_yet" for d in DIMENSIONS} for cid in concept_ids}
    if not concept_ids:
        return marks
    rows = session.exec(
        select(Evaluation)
        .where(Evaluation.user_id == user_id, Evaluation.concept_id.in_(concept_ids), Evaluation.superseded == False)  # noqa: E712
        .order_by(Evaluation.created_at, Evaluation.id)
    ).all()
    for e in rows:  # later rows overwrite earlier ones
        if not e.evidence and e.mark == "not_yet":
            continue  # not reached in that session, so it says nothing new
        marks[e.concept_id][e.dimension] = e.mark
    return marks


def is_explained(marks: dict) -> bool:
    return marks["C"] == "shown" and marks["A"] == "shown"


def concept_map(session: Session, user_id: int, course_id: int) -> list[dict]:
    concepts = session.exec(
        select(Concept).where(Concept.course_id == course_id).order_by(Concept.group_index, Concept.position, Concept.id)
    ).all()
    ids = [c.id for c in concepts]
    prereqs: dict[int, list[int]] = {cid: [] for cid in ids}
    if ids:
        for p in session.exec(select(Prereq).where(Prereq.concept_id.in_(ids))).all():
            prereqs[p.concept_id].append(p.requires_id)
    marks = dimension_marks(session, user_id, ids)

    out = []
    for c in concepts:
        m = marks[c.id]
        explained = is_explained(m)
        unlocked = all(is_explained(marks[r]) for r in prereqs[c.id] if r in marks)
        started = any(v != "not_yet" for v in m.values())
        status = "shown" if explained else "in_progress" if started else "available" if unlocked else "locked"
        out.append(
            {
                "id": c.id,
                "key": c.key,
                "name": c.name,
                "summary": c.summary,
                "group_index": c.group_index,
                "group_label": c.group_label,
                "prereq_ids": prereqs[c.id],
                "dims": m,
                "status": status,
                "source_page": c.source_page,
                "source_quote": c.source_quote,
            }
        )

    # Up next: keep going on something in progress, otherwise the first available concept.
    nxt = next((x for x in out if x["status"] == "in_progress"), None) or next(
        (x for x in out if x["status"] == "available"), None
    )
    if nxt:
        nxt["up_next"] = True
    return out
