"""The classroom: you teach at the front, and four AI students learn from you.

Each student is curious about one C·A·R·T dimension and asks that kind of
question. They remember what you taught them (your own words, from the
evaluator's evidence), get fuzzy when a recheck is due and start forgetting
if it's left too long. The class earns a letter grade, D up to A+, for how
much of the course it understands. That grade is the class's report card,
not yours: your scores stay with the separate evaluator.
"""
import math

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import get_session
from mastery import DIMENSION_NAMES, concept_map
from packs import pack_concept
from models import ClassStudent, Concept, Evaluation, Misconception, Prereq, User

router = APIRouter(prefix="/api", tags=["classroom"])

ROSTER = [
    {"key": "sam", "name": "Sam", "dimension": "C", "role": "The curious one", "line": "Wants to know what it really is.", "color": "lime"},
    {"key": "juno", "name": "Juno", "dimension": "A", "role": "The hands-on one", "line": "Won't believe it without an example.", "color": "sky"},
    {"key": "rafa", "name": "Rafa", "dimension": "R", "role": "The skeptic", "line": "Always asks “but what if…?”", "color": "coral"},
    {"key": "wren", "name": "Wren", "dimension": "T", "role": "The big-picture one", "line": "Wonders where else it shows up.", "color": "violet"},
]
BY_KEY = {s["key"]: s for s in ROSTER}

# Which student asks which question. "settle" is Juno reading back a mix-up
# from their notes, for you to confirm or correct.
# "debate" is Rafa and Wren disagreeing about a common mix-up, for you to settle.
ASKER = {"define": "sam", "distinguish": "sam", "apply": "juno", "whatif": "rafa", "transfer": "wren", "settle": "juno", "debate": "rafa"}

# The class's grade climbs in equal steps of the course's total xp; A+ means
# every student fully understands every concept.
GRADES = ["D", "D+", "C-", "C", "C+", "B-", "B", "B+", "A-", "A", "A+"]
GRADE_TITLES = {"D": "First day", "C": "Getting the hang of it", "B": "Sharp class", "A": "Honors class", "A+": "Top of the school"}

FORGET_AFTER_DAYS = 7  # this long past a due review, the class starts forgetting


def grade_for(xp: int, max_xp: int) -> dict:
    step = max_xp / (len(GRADES) - 1) if max_xp else 0
    idx = min(len(GRADES) - 1, int(xp // step)) if step else 0
    grade = GRADES[idx]
    nxt = GRADES[idx + 1] if idx + 1 < len(GRADES) else None
    return {
        "grade": grade,
        "grade_index": idx,
        "title": GRADE_TITLES.get(grade, GRADE_TITLES[grade[0]]),
        "next_grade": nxt,
        "grade_floor_xp": math.ceil(idx * step),
        "next_grade_xp": math.ceil((idx + 1) * step) if nxt else max_xp,
    }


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
            ex = evals.get((rid, "A"))
            example = ex.evidence if ex and ex.mark != "not_yet" and ex.evidence != e.evidence else ""
            return {"concept": prev.name, "quote": e.evidence, "example": example, "student": "sam"}
    return None


def open_mixup(db: Session, user_id: int, concept: Concept) -> dict | None:
    """An open misconception on this concept or one it builds on, for a
    student to read back from their notes."""
    req_ids = [p.requires_id for p in db.exec(select(Prereq).where(Prereq.concept_id == concept.id)).all()]
    rows = db.exec(
        select(Misconception).where(
            Misconception.user_id == user_id,
            Misconception.concept_id.in_([concept.id] + req_ids),
            Misconception.status == "open",
        )
    ).all()
    if not rows:
        return None
    m = sorted(rows, key=lambda m: (m.concept_id != concept.id, m.id))[0]
    src = db.get(Concept, m.concept_id)
    return {
        "key": m.key,
        "label": m.label,
        "concept_id": m.concept_id,
        "concept": src.name if src else "",
        "same": m.concept_id == concept.id,
        **_judging(src, m.key),
    }


def _judging(concept: Concept | None, key: str) -> dict:
    """What a correct correction of this mix-up should mention, and how to spot
    the mix-up being repeated."""
    pc = pack_concept(concept.pack_key, concept.key) if concept and concept.pack_key else None
    if not pc:
        return {"patterns": [], "fix": []}
    mc = next((m for m in pc["misconceptions"] if m["key"] == key), None)
    fix = [p for group in pc["comprehension"] for p in group if len(p) >= 4]
    return {"patterns": mc["patterns"] if mc else [], "fix": fix}


def debate_for(concept: Concept, skip_key: str | None = None) -> dict | None:
    """A common mix-up about this concept for two students to argue over."""
    pc = pack_concept(concept.pack_key, concept.key) if concept.pack_key else None
    if not pc:
        return None
    mc = next((m for m in pc["misconceptions"] if m["key"] != skip_key), None)
    if not mc:
        return None
    return {"key": mc["key"], "label": mc["label"], "claimer": "wren", "doubter": "rafa", **_judging(concept, mc["key"])}


def classroom_payload(db: Session, user: User, course_id: int) -> dict:
    from planner import _aware, due_rechecks
    from models import utcnow

    cmap = concept_map(db, user.id, course_id)
    ids = [c["id"] for c in cmap]
    names = {c["id"]: c["name"] for c in cmap}
    evals = _latest_evals(db, user.id, ids)
    now = utcnow()
    overdue = {r.concept_id: (now - _aware(r.due_at)).days for r in due_rechecks(db, user.id, course_id)}
    fuzzy_ids = set(overdue)
    forgotten = {cid for cid, days in overdue.items() if days >= FORGET_AFTER_DAYS}

    def memory_state(cid, mark):
        if cid in forgotten:
            return "forgetting"
        if cid in fuzzy_ids:
            return "fuzzy"
        return "solid" if mark == "shown" else "shaky"

    students, xp = [], 0
    for s in roster(db, user.id):
        d = s["dimension"]
        shown = [c for c in cmap if c["dims"][d] == "shown"]
        partial = [c for c in cmap if c["dims"][d] == "partial"]
        # Concepts the class is forgetting don't count until you review them.
        mine = 10 * sum(c["id"] not in forgotten for c in shown) + 4 * sum(c["id"] not in forgotten for c in partial)
        xp += mine
        memories = []
        for c in shown + partial:
            e = evals.get((c["id"], d))
            if e:
                memories.append(
                    {
                        "concept_id": c["id"],
                        "concept": c["name"],
                        "quote": e.evidence,
                        "state": memory_state(c["id"], c["dims"][d]),
                    }
                )
        students.append(
            {
                **s,
                "knows": len(shown),
                "shaky": len(partial),
                "memories": memories,
                "xp": mine,
                "max_xp": 10 * len(cmap),
                **{k: v for k, v in grade_for(mine, 10 * len(cmap)).items() if k != "title"},
            }
        )

    confusions = db.exec(
        select(Misconception).where(
            Misconception.user_id == user.id, Misconception.course_id == course_id, Misconception.status == "open"
        )
    ).all()
    # The class grade is the class average: total xp over what all four could earn,
    # which is the mean of the students' own scores.
    max_xp = 10 * len(ROSTER) * len(cmap)
    return {
        "students": students,
        "xp": xp,
        "max_xp": max_xp,
        **grade_for(xp, max_xp),
        "total": len(cmap),
        "fuzzy": [
            {"concept_id": cid, "concept": names[cid], "forgetting": cid in forgotten, "days_overdue": overdue[cid]}
            for cid in ids
            if cid in fuzzy_ids
        ],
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
