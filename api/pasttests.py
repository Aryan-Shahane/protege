"""Past exams, practice tests and quizzes as course material.

A file marked as a past exam isn't read like slides: its questions never
become concepts or get quoted as "your slides". Instead it's split into
questions, each linked to the concept it tests, and those real questions
come first in quizzes and unit tests.

The splitter is rule-based, for clearly numbered questions. Azure AI
Document Intelligence replaces it for scanned or unusual layouts.
"""
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, delete, select

from auth import current_user
from courses import get_owned_course
from db import get_session
from models import Concept, Material, PastQuestion, User
from packs import pack_concept
from textutil import clip

router = APIRouter(prefix="/api", tags=["past exams"])

ROLES = ("slides", "exam")

_POINTS = re.compile(r"\(\s*\d+(\.\d+)?\s*(points?|pts?|marks?)\s*(,[^)]*)?\)", re.I)
_QUESTION = re.compile(r"^\s*(?:(?:question|problem|exercise|q)\s*)?(\d{1,2})\s*[.):]\s+(.+)$", re.I)
_QUESTION_WORD = re.compile(r"^\s*(?:question|problem|exercise)\s+(\d{1,2})\b[.:]?\s*(.*)$", re.I)
# Answer bubbles as PDFs print them (©, ○, ◯, □), or lettered choices.
_BUBBLE = re.compile(r"^\s*[\u00a9\u25cb\u25ef\u25a1\u2610\u274f\u2b58\u26aa]\s*(.+)$")
# Lettered choices: "A." "b)" "C)". "(a)" is a part of the question, not a choice.
_LETTER = re.compile(r"^\s*([A-Ea-e])[.)]\s+(.+)$")
_LABEL = re.compile(r"^\s*[A-Z][\w ]{1,24}:\s*[\w ,\-]{1,30}$")  # "Analysis: SQL"
_ANSWER = re.compile(r"^\s*(?:answer|ans|solution|correct answer)\s*[:\-\u2013]\s*(.+)$", re.I)
_KEY_HEADING = re.compile(r"^\s*(answer key|answers|solutions)\s*:?\s*$", re.I)
_KEY_LINE = re.compile(r"^\s*(\d{1,2})\s*[.):\-]?\s*([A-Ea-e])\s*$")
_NOISE = re.compile(r"^\s*(page\s*\d+|\d+|name:?|id:?|[\W_]+)\s*$", re.I)
_SECTION = re.compile(r"^\s*(\d|[IVX]+)\s+([A-Z][A-Za-z ]{3,40}?)(\s*\(.*\))?\s*$")


def _clean(text: str) -> str:
    text = text.replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb00", "ff").replace("\ufb03", "ffi").replace("\ufb04", "ffl")
    return text


def split_questions(pages: list[str]) -> list[dict]:
    """Numbered questions from a past exam's pages.

    Numbering may restart in each section (1-8, then 1-10, ...). A number
    counts as a new question only if it's the next one or a restart at 1, so
    numbered lists inside a question don't split it."""
    out: list[dict] = []
    cur = None
    last = 0
    section = ""
    in_key = False
    key: dict[str, str] = {}

    def finish():
        if cur and cur["text"].strip():
            out.append(cur)

    for page_no, raw in enumerate(pages, start=1):
        for line in _clean(raw).splitlines():
            if not line.strip() or _NOISE.match(line):
                continue
            if _KEY_HEADING.match(line):
                in_key = True
                continue
            if in_key:
                k = _KEY_LINE.match(line)
                if k:
                    key[k.group(1)] = k.group(2).upper()
                continue
            sec = _SECTION.match(line)
            if sec and not _QUESTION.match(line):
                section = sec.group(2).strip()
                finish()
                cur = None  # skip the section's instructions until its first question
                continue
            q = _QUESTION.match(line) or _QUESTION_WORD.match(line)
            if q:
                n = int(q.group(1))
                if n == last + 1 or n == 1:
                    finish()
                    last = n
                    cur = {"number": str(n), "section": section, "page": page_no, "text": _POINTS.sub("", q.group(2)).strip(), "options": [], "letters": [], "answer": ""}
                    continue
            if cur is None:
                continue
            if _LABEL.match(line) and len(line.split()) <= 4:
                continue
            a = _ANSWER.match(line)
            if a:
                cur["answer"] = a.group(1).strip()
                continue
            b = _BUBBLE.match(line)
            if b:
                cur["options"].append(b.group(1).strip())
                continue
            lt = _LETTER.match(line)
            if lt and len(lt.group(2).split()) <= 12 and _looks_choice(cur):
                cur["options"].append(lt.group(2).strip())
                cur["letters"].append(lt.group(1).upper())
                continue
            if cur["options"] and len(line.split()) <= 6 and not lt:
                # A choice that wrapped onto the next line.
                cur["options"][-1] += " " + line.strip()
                continue
            cur["text"] += " " + line.strip()
    finish()

    for i, q in enumerate(out):
        text = re.sub(r"\s+", " ", q["text"]).strip()
        q["text"] = clip(re.sub(r"([a-z])- ([a-z])", r"\1\2", text), 1400)
        # A letter in the answer key only means something for a question with
        # choices (numbering restarts per section, so "1. B" isn't for a written Q1).
        ans = q["answer"] or (key.get(q["number"], "") if q["options"] else "")
        if re.fullmatch(r"\(?[A-Ea-e]\)?\.?", ans.strip()):
            idx = "ABCDE".index(ans.strip("().").upper())
            ans = q["options"][idx] if idx < len(q["options"]) else ""
        q["answer"] = ans
        q["position"] = i
        q.pop("letters", None)
    return out


def _looks_choice(cur) -> bool:
    t = cur["text"].lower()
    return "which" in t or t.rstrip().endswith("?") or bool(cur["options"])


# ------------------------------------------------------------------ linking to concepts

def _terms(c: Concept) -> tuple[list[str], list[str]]:
    pc = pack_concept(c.pack_key, c.key) if c.pack_key else None
    strong = {c.name.lower(), *[a.lower() for a in (pc["aliases"] if pc else [])]}
    weak = [k.lower() for k in c.keywords.split(",") if len(k) > 3]
    return [s for s in strong if len(s) > 2], weak


def _variants(term: str) -> list[str]:
    """p-values -> p-value, p value; errors -> error."""
    out = {term, term.replace("-", " ")}
    for t in list(out):
        if t.endswith("s") and len(t) > 4:
            out.add(t[:-1])
    return list(out)


def _has(t: str, term: str) -> bool:
    return any(re.search(rf"(?<![a-z0-9]){re.escape(v)}(?![a-z0-9])", t) for v in _variants(term))


def best_concept(text: str, concepts: list[Concept]):
    """The concept a question is about: its name (or an alias) in the question
    counts most; each part of a name like "SVD and PCA" counts too. Keywords
    only add weight, they can't link a question on their own."""
    t = text.lower()
    best, score = None, 0
    for c in concepts:
        strong, weak = _terms(c)
        named = sum(1 for term in strong if _has(t, term))
        parts = {p.strip() for term in strong for p in re.split(r"\s+(?:and|&|vs\.?|or)\s+|,|/", term) if len(p.strip()) >= 3} - set(strong)
        part_hits = sum(1 for p in parts if _has(t, p))
        if not named and not part_hits:
            continue
        s = 4 * named + 3 * part_hits + sum(1 for term in weak if _has(t, term))
        if s > score:
            best, score = c, s
    return best


def relink(db: Session, course_id: int) -> None:
    """Link every past question in the course to the concept it tests. Called
    after a past exam is added and after the concept map is rebuilt."""
    concepts = db.exec(select(Concept).where(Concept.course_id == course_id)).all()
    for q in db.exec(select(PastQuestion).where(PastQuestion.course_id == course_id)).all():
        # The question itself says what it tests; the choices (mostly wrong
        # answers) only help when the question alone names nothing.
        c = best_concept(q.text, concepts) or best_concept(" ".join(json.loads(q.options_json)), concepts)
        q.concept_id = c.id if c else None
        db.add(q)
    db.commit()


def index_material(db: Session, m: Material) -> int:
    """(Re)build the questions for one material from its pages."""
    db.exec(delete(PastQuestion).where(PastQuestion.material_id == m.id))
    n = 0
    if m.role == "exam":
        for q in split_questions(json.loads(m.pages_json or "[]")):
            db.add(PastQuestion(course_id=m.course_id, material_id=m.id, position=q["position"], section=q["section"], number=q["number"],
                                page=q["page"], text=q["text"], options_json=json.dumps(q["options"]), answer=q["answer"]))
            n += 1
    db.commit()
    relink(db, m.course_id)
    return n


def question_out(q: PastQuestion, concept_names: dict, filename: str = "") -> dict:
    return {
        "id": q.id,
        "material_id": q.material_id,
        "material": filename,
        "number": q.number,
        "section": q.section,
        "page": q.page,
        "text": q.text,
        "options": json.loads(q.options_json),
        "has_answer": bool(q.answer),
        "concept_id": q.concept_id,
        "concept": concept_names.get(q.concept_id, ""),
    }


def for_concept(db: Session, concept: Concept) -> list[PastQuestion]:
    return db.exec(select(PastQuestion).where(PastQuestion.concept_id == concept.id).order_by(PastQuestion.material_id, PastQuestion.position)).all()


def source_label(db: Session, q: PastQuestion) -> str:
    m = db.get(Material, q.material_id)
    name = m.filename if m else "past exam"
    where = f"{q.section}, " if q.section else ""
    return f"{name} \u00b7 {where}Q{q.number}, p. {q.page}"


# ------------------------------------------------------------------ routes

class RoleIn(BaseModel):
    role: str


class LinkIn(BaseModel):
    concept_id: int | None = None


@router.patch("/materials/{material_id}")
def set_role(material_id: int, body: RoleIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if body.role not in ROLES:
        raise HTTPException(422, "Role must be slides or exam.")
    m = db.get(Material, material_id)
    if not m:
        raise HTTPException(404, "File not found.")
    get_owned_course(m.course_id, user, db)
    m.role = body.role
    db.add(m)
    db.commit()
    index_material(db, m)
    from materials import material_out

    return material_out(m, db)


@router.get("/courses/{course_id}/past-questions")
def list_questions(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    get_owned_course(course_id, user, db)
    names = {c.id: c.name for c in db.exec(select(Concept).where(Concept.course_id == course_id)).all()}
    files = {m.id: m.filename for m in db.exec(select(Material).where(Material.course_id == course_id)).all()}
    rows = db.exec(select(PastQuestion).where(PastQuestion.course_id == course_id).order_by(PastQuestion.material_id, PastQuestion.position)).all()
    return [question_out(q, names, files.get(q.material_id, "")) for q in rows]


@router.patch("/past-questions/{question_id}")
def link_question(question_id: int, body: LinkIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    q = db.get(PastQuestion, question_id)
    if not q:
        raise HTTPException(404, "Question not found.")
    get_owned_course(q.course_id, user, db)
    names = {c.id: c.name for c in db.exec(select(Concept).where(Concept.course_id == q.course_id)).all()}
    if body.concept_id is not None and body.concept_id not in names:
        raise HTTPException(422, "That concept isn't in this course.")
    q.concept_id = body.concept_id
    db.add(q)
    db.commit()
    return question_out(q, names)
