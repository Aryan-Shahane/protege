"""Learn on your own: courses that don't come from a class.

Two ways in:
- A starter course: a ready-made course with its own notes, a practice set
  and practice links (the coding-interview course is the sample). Starting
  one adds those to your course and builds the concept map.
- Your own topic: list the topics you want to learn, in order, and they
  become your concept map. Add notes, articles or book chapters as
  materials like any course; once Azure OpenAI is connected it fills in
  explanations for topics your materials don't cover.
"""
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import get_session
from models import Concept, Course, Material, Prereq, User
import pack_coding

router = APIRouter(prefix="/api", tags=["learn on your own"])

STARTERS = [
    {
        "key": "coding-interview",
        "title": "Coding interview patterns",
        "subject": "Computer science",
        "unit": "Coding interview patterns",
        "blurb": "Big-O, hash maps, two pointers, sliding windows, binary search, BFS and DFS, and dynamic programming. Teach each pattern back to the class, talk through original practice problems, then practice on LeetCode.",
        "for": "Interview prep",
        "pack": pack_coding.CODING_PATTERNS,
        "notes": (pack_coding.NOTES_TITLE, pack_coding.NOTES_PAGES),
        "practice": (pack_coding.PRACTICE_TITLE, pack_coding.PRACTICE_TEXT),
    },
]

MAX_TOPICS = 20


def starter_by_key(key: str):
    return next((s for s in STARTERS if s["key"] == key), None)


def starter_out(s: dict) -> dict:
    return {
        "key": s["key"],
        "title": s["title"],
        "subject": s["subject"],
        "unit": s["unit"],
        "blurb": s["blurb"],
        "for": s["for"],
        "concepts": [c["name"] for c in s["pack"]["concepts"]],
    }


@router.get("/starters")
def list_starters():
    return [starter_out(s) for s in STARTERS]


class StarterIn(BaseModel):
    key: str


@router.post("/courses/{course_id}/starter")
def use_starter(course_id: int, body: StarterIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Add a starter course's notes and practice set, then build the map."""
    from concepts import build_map
    from materials import _add, _text_pages

    course = get_owned_course(course_id, user, session)
    s = starter_by_key(body.key)
    if not s:
        raise HTTPException(404, "That starter course doesn't exist.")
    have = {m.filename for m in session.exec(select(Material).where(Material.course_id == course.id)).all()}
    title, pages = s["notes"]
    if title not in have:
        _add(session, course.id, title, "sample", pages)
    ptitle, ptext = s["practice"]
    if ptitle not in have:
        _add(session, course.id, ptitle, "sample", _text_pages(ptext.encode()), role="exam")
    course.mode = "self"
    course.subject = course.subject or s["subject"]
    course.unit = course.unit or s["unit"]
    session.add(course)
    session.commit()
    return build_map(course.id, user, session)


class OutlineIn(BaseModel):
    topics: list[str] = PField(min_length=1)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "topic"


@router.post("/courses/{course_id}/outline")
def set_outline(course_id: int, body: OutlineIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Your own topic: the topics you list, in order, become the map. Each
    builds on the one before it; you can change that on the review page."""
    from concepts import _clear_map, map_payload

    course = get_owned_course(course_id, user, session)
    names, seen = [], set()
    for raw in body.topics:
        name = re.sub(r"^\s*([-*\u2022]|\d+[.)])\s*", "", raw).strip()[:80]
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    if not names:
        raise HTTPException(422, "List at least one topic.")
    if len(names) > MAX_TOPICS:
        raise HTTPException(422, f"Start with up to {MAX_TOPICS} topics. You can add more later.")
    _clear_map(session, course.id)
    prev = None
    groups = max(1, (len(names) + 2) // 3)
    for pos, name in enumerate(names):
        g = min(pos // 3, groups - 1)
        row = Concept(course_id=course.id, key=_slug(name), name=name, summary="", group_index=g, group_label=f"Part {g + 1}",
                      position=pos, keywords=",".join(w for w in re.findall(r"[a-z]{4,}", name.lower())[:4]))
        session.add(row)
        session.flush()
        if prev:
            session.add(Prereq(concept_id=row.id, requires_id=prev.id))
        prev = row
    course.mode = "self"
    course.map_confirmed = False
    session.add(course)
    session.commit()
    from pasttests import relink

    relink(session, course.id)
    return map_payload(session, user, course)


def practice_links(concept: Concept) -> list[dict]:
    """Practice links for a concept from a starter course (by URL only)."""
    from packs import pack_concept

    pc = pack_concept(concept.pack_key, concept.key) if concept.pack_key else None
    return list(pc.get("links", [])) if pc else []
