"""The classroom: you teach at the front, and four AI students learn from you.

Each student is curious about one C·A·R·T dimension and asks that kind of
question. They remember what you taught them (your own words, from the
evaluator's evidence), get fuzzy when a recheck is due, and the class levels
up as they understand more. Students never grade: scoring stays with the
separate evaluator.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import get_session
from mastery import DIMENSION_NAMES, concept_map
from models import ClassStudent, Concept, Evaluation, Misconception, Prereq, User

router = APIRouter(prefix="/api", tags=["classroom"])

ROSTER = [
    {"key": "sam", "name": "Sam", "dimension": "C", "role": "The curious one", "line": "Wants to know what it really is.", "color": "lime"},
    {"key": "juno", "name": "Juno", "dimension": "A", "role": "The hands-on one", "line": "Won't believe it without an example.", "color": "sky"},
    {"key": "rafa", "name": "Rafa", "dimension": "R", "role": "The skeptic", "line": "Always asks “but what if…?”", "color": "coral"},
    {"key": "wren", "name": "Wren", "dimension": "T", "role": "The big-picture one", "line": "Wonders where else it shows up.", "color": "violet"},
]
BY_KEY = {s["key"]: s for s in ROSTER}

# Which student asks which of the five questions.
ASKER = {"define": "sam", "distinguish": "sam", "apply": "juno", "whatif": "rafa", "transfer": "wren"}

CLASS_TITLES = ["First day", "Getting the hang of it", "Study group", "Sharp class", "Honors class", "Top of the school"]


def student_for(question_key: str) -> str:
    return ASKER.get(question_key, "sam")


def roster(db: Session, user_id: int) -> list[dict]:
    names = {r.key: r.name for r in db.exec(select(ClassStudent).where(ClassStudent.user_id == user_id)).all()}
    return [{**s, "name": names.get(s["key"], s["name"]), "dim_name": DIMENSION_NAMES[s["dimension"]]} for s in ROSTER]


def _latest_evals(db: Session, user_id: int, concept_ids: list[int]) -> dict:
    """(concept_id, dimension) -> latest evaluation with evidence."""
    out = {}
    if not concept_ids:
        return out
    rows = db.exec(
        select(Evaluation)
        .where(Evaluation.user_id == user_id, Evaluation.concept_id.in_(concept_ids), Evaluation.superseded == False)  # noqa: E712
        .order_by(Evaluation.created_at, Evaluation.id)
    ).all()
    for e in rows:
        if e.evidence:
            out[(e.concept_id, e.dimension)] = e
    return out


def recall(db: Session, user_id: int, concept: Concept) -> dict | None:
    """Something the class remembers from a prerequisite you already taught."""
    req_ids = [p.requires_id for p in db.exec(select(Prereq).where(Prereq.concept_id == concept.id)).all()]
    if not req_ids:
        return None
    evals = _latest_evals(db, user_id, req_ids)
    for rid in req_ids:
        e = evals.get((rid, "C"))
        if e and e.mark == "shown":
            prev = db.get(Concept, rid)
            return {"concept": prev.name, "quote": e.evidence, "student": "sam"}
    return None


def classroom_payload(db: Session, user: User, course_id: int) -> dict:
    from planner import due_rechecks

    cmap = concept_map(db, user.id, course_id)
    ids = [c["id"] for c in cmap]
    names = {c["id"]: c["name"] for c in cmap}
    evals = _latest_evals(db, user.id, ids)
    fuzzy_ids = {r.concept_id for r in due_rechecks(db, user.id, course_id)}

    students, xp = [], 0
    for s in roster(db, user.id):
        d = s["dimension"]
        shown = [c for c in cmap if c["dims"][d] == "shown"]
        partial = [c for c in cmap if c["dims"][d] == "partial"]
        xp += 10 * len(shown) + 4 * len(partial)
        memories = []
        for c in shown + partial:
            e = evals.get((c["id"], d))
            if e:
                memories.append(
                    {
                        "concept_id": c["id"],
                        "concept": c["name"],
                        "quote": e.evidence,
                        "state": "fuzzy" if c["id"] in fuzzy_ids else "solid" if c["dims"][d] == "shown" else "shaky",
                    }
                )
        students.append({**s, "knows": len(shown), "shaky": len(partial), "memories": memories})

    confusions = db.exec(
        select(Misconception).where(
            Misconception.user_id == user.id, Misconception.course_id == course_id, Misconception.status == "open"
        )
    ).all()
    max_xp = 10 * len(ROSTER) * len(cmap)  # every student shows every concept
    level = 1 + xp // 50
    return {
        "students": students,
        "xp": xp,
        "max_xp": max_xp,
        "level": level,
        "title": CLASS_TITLES[min(level - 1, len(CLASS_TITLES) - 1)],
        "next_level_xp": level * 50,
        "total": len(cmap),
        "fuzzy": [{"concept_id": cid, "concept": names[cid]} for cid in ids if cid in fuzzy_ids],
        "confusions": [{"label": m.label, "concept_id": m.concept_id, "concept": names.get(m.concept_id, "")} for m in confusions],
    }


@router.get("/classroom")
def read_roster(user: User = Depends(current_user), db: Session = Depends(get_session)):
    return roster(db, user.id)


class Rename(BaseModel):
    name: str = PField(min_length=1, max_length=24)


@router.patch("/classroom/students/{key}")
def rename_student(key: str, body: Rename, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if key not in BY_KEY:
        raise HTTPException(404, "No such student.")
    row = db.exec(select(ClassStudent).where(ClassStudent.user_id == user.id, ClassStudent.key == key)).first()
    row = row or ClassStudent(user_id=user.id, key=key, name=body.name.strip())
    row.name = body.name.strip()
    db.add(row)
    db.commit()
    return roster(db, user.id)


@router.get("/courses/{course_id}/classroom")
def read_classroom(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    get_owned_course(course_id, user, db)
    return classroom_payload(db, user, course_id)
