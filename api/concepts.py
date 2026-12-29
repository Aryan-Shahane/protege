"""F3 · Concept map: build it from materials, review and edit it, read it."""
import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, delete, select

from ai import get_ai
from auth import current_user
from courses import get_owned_course
from db import get_session
from mastery import DIMENSION_NAMES, DIMENSIONS, concept_map
from materials import course_pages
from models import Concept, Course, Prereq, User

router = APIRouter(prefix="/api", tags=["concepts"])


def owned_concept(concept_id: int, user: User, session: Session) -> Concept:
    c = session.get(Concept, concept_id)
    if not c:
        raise HTTPException(404, "Concept not found.")
    get_owned_course(c.course_id, user, session)
    return c


def map_payload(session: Session, user: User, course: Course) -> dict:
    concepts = concept_map(session, user.id, course.id)
    groups: dict[int, str] = {}
    for c in concepts:
        groups.setdefault(c["group_index"], c["group_label"])
    by_dim = {
        d: {"name": DIMENSION_NAMES[d], "shown": sum(1 for c in concepts if c["dims"][d] == "shown")} for d in DIMENSIONS
    }
    return {
        "course_id": course.id,
        "map_confirmed": course.map_confirmed,
        "groups": [{"index": i, "label": groups[i]} for i in sorted(groups)],
        "concepts": concepts,
        "total": len(concepts),
        "explained": sum(1 for c in concepts if c["status"] == "shown"),
        "by_dimension": by_dim,
    }


def _clear_map(session: Session, course_id: int):
    ids = [c.id for c in session.exec(select(Concept).where(Concept.course_id == course_id)).all()]
    if ids:
        session.exec(delete(Prereq).where(Prereq.concept_id.in_(ids)))
        session.exec(delete(Prereq).where(Prereq.requires_id.in_(ids)))
        session.exec(delete(Concept).where(Concept.id.in_(ids)))


@router.post("/courses/{course_id}/concepts/extract")
def build_map(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    course = get_owned_course(course_id, user, session)
    pages = course_pages(session, course_id)
    if not pages:
        raise HTTPException(422, "Add at least one file with readable text first.")
    result = get_ai().extract_concepts(pages)
    if not result["concepts"]:
        raise HTTPException(422, "No concepts found in these files. Try adding slides or notes with headings.")

    _clear_map(session, course_id)
    by_key: dict[str, Concept] = {}
    for pos, c in enumerate(result["concepts"]):
        src = c.get("source") or {}
        row = Concept(
            course_id=course_id,
            key=c["key"],
            name=c["name"],
            summary=c.get("summary", ""),
            group_index=c["group"],
            group_label=result["groups"][c["group"]] if c["group"] < len(result["groups"]) else "",
            position=pos,
            pack_key=result["pack_key"],
            keywords=",".join(c.get("keywords", [])),
            source_material_id=src.get("material_id"),
            source_page=src.get("page"),
            source_quote=src.get("quote", ""),
        )
        session.add(row)
        session.flush()
        by_key[c["key"]] = row
    for c in result["concepts"]:
        for req in c["prereqs"]:
            if req in by_key:
                session.add(Prereq(concept_id=by_key[c["key"]].id, requires_id=by_key[req].id))
    course.map_confirmed = False
    session.add(course)
    session.commit()
    from pasttests import relink

    relink(session, course_id)
    return map_payload(session, user, course)


@router.get("/courses/{course_id}/concepts")
def read_map(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return map_payload(session, user, get_owned_course(course_id, user, session))


@router.post("/courses/{course_id}/concepts/confirm")
def confirm_map(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    course = get_owned_course(course_id, user, session)
    course.map_confirmed = True
    session.add(course)
    session.commit()
    return map_payload(session, user, course)


class ConceptIn(BaseModel):
    name: str = PField(min_length=1, max_length=80)
    summary: str = ""
    group_index: int = PField(default=0, ge=0, le=20)
    prereq_ids: list[int] = []


class ConceptPatch(BaseModel):
    name: Optional[str] = PField(default=None, min_length=1, max_length=80)
    summary: Optional[str] = None
    group_index: Optional[int] = PField(default=None, ge=0, le=20)
    prereq_ids: Optional[list[int]] = None


def _set_prereqs(session: Session, concept: Concept, prereq_ids: list[int]):
    session.exec(delete(Prereq).where(Prereq.concept_id == concept.id))
    for rid in set(prereq_ids):
        other = session.get(Concept, rid)
        if not other or other.course_id != concept.course_id or rid == concept.id:
            raise HTTPException(422, "Prerequisites must be other concepts in this course.")
        session.add(Prereq(concept_id=concept.id, requires_id=rid))


def _group_label(session: Session, course_id: int, group_index: int) -> str:
    same = session.exec(select(Concept).where(Concept.course_id == course_id, Concept.group_index == group_index)).first()
    return same.group_label if same else f"Part {group_index + 1}"


@router.post("/courses/{course_id}/concepts")
def add_concept(course_id: int, body: ConceptIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    get_owned_course(course_id, user, session)
    key = re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-") or "concept"
    c = Concept(
        course_id=course_id,
        key=key,
        name=body.name.strip(),
        summary=body.summary.strip(),
        group_index=body.group_index,
        group_label=_group_label(session, course_id, body.group_index),
        position=999,
    )
    session.add(c)
    session.flush()
    _set_prereqs(session, c, body.prereq_ids)
    session.commit()
    session.refresh(c)
    return {"id": c.id}


@router.patch("/concepts/{concept_id}")
def edit_concept(concept_id: int, body: ConceptPatch, user: User = Depends(current_user), session: Session = Depends(get_session)):
    c = owned_concept(concept_id, user, session)
    data = body.model_dump(exclude_unset=True)
    if "name" in data:
        c.name = data["name"].strip()
    if "summary" in data:
        c.summary = data["summary"].strip()
    if "group_index" in data:
        c.group_index = data["group_index"]
        c.group_label = _group_label(session, c.course_id, c.group_index)
    if "prereq_ids" in data:
        _set_prereqs(session, c, data["prereq_ids"])
    session.add(c)
    session.commit()
    return {"ok": True}


@router.delete("/concepts/{concept_id}")
def remove_concept(concept_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    c = owned_concept(concept_id, user, session)
    session.exec(delete(Prereq).where((Prereq.concept_id == c.id) | (Prereq.requires_id == c.id)))
    session.delete(c)
    session.commit()
    return {"ok": True}
