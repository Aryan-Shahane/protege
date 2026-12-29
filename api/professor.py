"""Professor mode: swap seats. A professor lectures, you sit in the class
with your four classmates, and then everyone takes a quiz or a unit test.

New tables only: Lecture and QuizAttempt. Nothing here changes your C·A·R·T
marks: those still come from teaching.
"""
import json
import random
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

import mock_professor
import pasttests
import starters
from ai import get_ai
from auth import current_user
from classroom import roster
from context import concept_context
from db import get_session
from mastery import concept_map
from models import Concept, Lecture, QuizAttempt, User
from textutil import norm

router = APIRouter(prefix="/api", tags=["professor mode"])

TEST_MAX_CONCEPTS = 5
# How each classmate does on each kind of question before you've taught them
# anything, and after. Sam knows definitions, Rafa spots mistakes, Juno knows
# the examples from the slides, Wren is steady on everything.
STRENGTH = {"sam": "define", "rafa": "truefalse", "juno": "slides", "wren": None}


class AskIn(BaseModel):
    text: str
    at: int = 0  # how far into the lecture you were


class SubmitIn(BaseModel):
    answers: dict[str, str]


def _concept(db: Session, user: User, concept_id: int) -> Concept:
    c = db.get(Concept, concept_id)
    if not c:
        raise HTTPException(404, "Concept not found.")
    from models import Course

    course = db.get(Course, c.course_id)
    if not course or course.user_id != user.id:
        raise HTTPException(404, "Concept not found.")
    return c


def _lecture(db: Session, user: User, lecture_id: int) -> Lecture:
    lec = db.get(Lecture, lecture_id)
    if not lec or lec.user_id != user.id:
        raise HTTPException(404, "Lecture not found.")
    return lec


def lecture_payload(db: Session, lec: Lecture) -> dict:
    c = db.get(Concept, lec.concept_id)
    return {
        "id": lec.id,
        "course_id": lec.course_id,
        "concept": {"id": c.id, "name": c.name, "summary": c.summary, "source_material_id": c.source_material_id, "source_page": c.source_page,
                    "links": starters.practice_links(c)},
        "professor": mock_professor.PROFESSOR,
        "script": json.loads(lec.script_json),
        "asked": json.loads(lec.asked_json),
        "classmates": roster(db, lec.user_id),
    }


@router.post("/concepts/{concept_id}/lecture")
def start_lecture(concept_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    c = _concept(db, user, concept_id)
    ctx = concept_context(db, c)
    ctx["past"] = [{"label": pasttests.source_label(db, q), "number": q.number, "text": q.text, "answer": q.answer} for q in pasttests.for_concept(db, c)]
    lec = Lecture(user_id=user.id, course_id=c.course_id, concept_id=c.id, script_json=json.dumps(get_ai().lecture(ctx)))
    db.add(lec)
    db.commit()
    db.refresh(lec)
    return lecture_payload(db, lec)


@router.get("/lectures/{lecture_id}")
def read_lecture(lecture_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    return lecture_payload(db, _lecture(db, user, lecture_id))


@router.post("/lectures/{lecture_id}/ask")
def ask(lecture_id: int, body: AskIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    text = body.text.strip()
    if not text:
        raise HTTPException(422, "Type a question first.")
    if len(text) > 600:
        raise HTTPException(422, "Keep your question under 600 characters.")
    lec = _lecture(db, user, lecture_id)
    ctx = concept_context(db, db.get(Concept, lec.concept_id))
    asked = json.loads(lec.asked_json)
    asked.append({"question": text, "answer": get_ai().answer_question(ctx, text), "at": max(0, body.at)})
    lec.asked_json = json.dumps(asked)
    db.add(lec)
    db.commit()
    return lecture_payload(db, lec)


# ------------------------------------------------------------------ quizzes and tests

def _past_questions(db: Session, c: Concept, ctx: dict, limit: int) -> list[dict]:
    """Real questions from your past exams and quizzes about this concept.
    Multiple choice needs an answer key to be marked; written answers are
    marked on the answer key if there is one, otherwise on the concept's key
    ideas."""
    out = []
    pool = pasttests.for_concept(db, c)
    # A mix: one with choices, one written, then whatever's left.
    pool.sort(key=lambda q: 0 if json.loads(q.options_json) and q.answer else 1)
    if len(pool) > 1:
        written = next((q for q in pool if not json.loads(q.options_json)), None)
        if written and written not in pool[:limit]:
            pool.remove(written)
            pool.insert(1, written)
    for q in pool:
        if len(out) >= limit:
            break
        opts = json.loads(q.options_json)
        label = pasttests.source_label(db, q)
        if opts:
            if not q.answer or q.answer not in opts:
                continue
            out.append({"kind": "past", "type": "mc", "prompt": q.text, "options": opts, "answer": q.answer, "source": label, "material_id": q.material_id, "page": q.page,
                        "explain": f"Answer key: {q.answer}."})
        else:
            groups = list(ctx["comprehension"])
            if q.answer:
                words = [w for w in re.findall(r"[a-zA-Z]{5,}", q.answer.lower()) if w not in {"which", "there", "their", "because", "would"}]
                groups = [[w] for w in dict.fromkeys(words)][:4] or groups
            explain = f"Answer key: {q.answer}" if q.answer else f"Your file has no answer key, so this was marked on the key ideas of {c.name}: {c.summary}"
            out.append({"kind": "past", "type": "short", "prompt": q.text, "answer": q.answer, "groups": groups, "source": label, "material_id": q.material_id, "page": q.page, "explain": explain})
    return out


def _questions_for(db: Session, c: Concept, others: list[Concept], rng: random.Random, short: bool, past: int = 2) -> list[dict]:
    ctx = concept_context(db, c)
    qs = _past_questions(db, c, ctx, past)
    if any(q["type"] == "short" for q in qs):
        short = False  # a real written question replaces the generic one
    names = {c.name.lower(), *[a.lower() for a in ctx["aliases"]]}
    # A wrong option that mentions this concept could be argued right too, so leave those out.
    about_it = lambda text: any(n in text.lower() for n in names)  # noqa: E731
    distract = [o.summary for o in others if o.summary and o.summary != c.summary and not about_it(o.summary)]
    rng.shuffle(distract)
    if c.summary and len(distract) >= 2:
        opts = [c.summary] + distract[:3]
        rng.shuffle(opts)
        qs.append({"kind": "define", "type": "mc", "prompt": f"Which of these describes {c.name}?", "options": opts, "answer": c.summary,
                   "explain": f"{c.name}: {c.summary}"})
    if ctx["misconceptions"]:
        m = rng.choice(ctx["misconceptions"])
        qs.append({"kind": "truefalse", "type": "mc", "prompt": f"True or false: \u201c{m['label']}.\u201d", "options": ["True", "False"], "answer": "False",
                   "explain": f"False. It's a common mistake. {c.summary}"})
    quotes = [o.source_quote for o in others if o.source_quote and o.source_quote != c.source_quote and not about_it(o.source_quote)]
    rng.shuffle(quotes)
    if c.source_quote and len(quotes) >= 2:
        opts = [c.source_quote] + quotes[:2]
        rng.shuffle(opts)
        qs.append({"kind": "slides", "type": "mc", "prompt": f"Which line from your slides is about {c.name}?", "options": opts, "answer": c.source_quote,
                   "explain": f"From your slides: \u201c{c.source_quote}\u201d"})
    if short:
        qs.append({"kind": "short", "type": "short", "prompt": f"Explain {c.name} in your own words.", "answer": "",
                   "groups": ctx["comprehension"], "explain": f"A full answer covers: {c.summary}"})
    for q in qs:
        q["concept_id"], q["concept"] = c.id, c.name
    return qs


def _grade_short(text: str, groups) -> str:
    t = norm(text)
    if len(t.split()) < 4:
        return "wrong"
    hits = sum(1 for g in groups if any(p.lower() in t for p in g))
    need = max(1, min(2, len(groups)))
    return "right" if hits >= need else "half" if hits else "wrong"


def _public(q: dict, i: int) -> dict:
    return {"id": str(i), "type": q["type"], "kind": q["kind"], "prompt": q["prompt"], "options": q.get("options", []), "concept": q["concept"], "source": q.get("source", ""), "material_id": q.get("material_id"), "page": q.get("page")}


def attempt_payload(a: QuizAttempt, with_answers: bool = False) -> dict:
    qs = json.loads(a.questions_json)
    out = {"id": a.id, "kind": a.kind, "title": a.title, "concept_id": a.concept_id, "submitted": a.score is not None,
           "questions": [_public(q, i) for i, q in enumerate(qs)], "created_at": a.created_at}
    if a.score is not None:
        out.update(json.loads(a.result_json))
    return out


def _new_attempt(db: Session, user: User, course_id: int, kind: str, title: str, concept_id, qs: list[dict]) -> QuizAttempt:
    if not qs:
        raise HTTPException(409, "There isn't enough material for a quiz yet. Build your concept map first.")
    a = QuizAttempt(user_id=user.id, course_id=course_id, kind=kind, title=title, concept_id=concept_id, questions_json=json.dumps(qs))
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


@router.post("/lectures/{lecture_id}/quiz")
def start_quiz(lecture_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    lec = _lecture(db, user, lecture_id)
    c = db.get(Concept, lec.concept_id)
    others = db.exec(select(Concept).where(Concept.course_id == c.course_id, Concept.id != c.id)).all()
    qs = _questions_for(db, c, others, random.Random(f"{lec.id}-{c.id}"), short=True)
    return attempt_payload(_new_attempt(db, user, c.course_id, "quiz", f"Quiz: {c.name}", c.id, qs))


@router.post("/courses/{course_id}/unit-test")
def start_test(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    from courses import get_owned_course

    course = get_owned_course(course_id, user, db)
    concepts = db.exec(select(Concept).where(Concept.course_id == course.id)).all()
    by_id = {c.id: c for c in concepts}
    lectured = {l.concept_id for l in db.exec(select(Lecture).where(Lecture.user_id == user.id, Lecture.course_id == course.id)).all()}
    # Lectured or unlocked concepts, in map order.
    pick = [by_id[m["id"]] for m in concept_map(db, user.id, course.id) if m["id"] in lectured or m["status"] != "locked"][:TEST_MAX_CONCEPTS]
    n = len(db.exec(select(QuizAttempt).where(QuizAttempt.user_id == user.id, QuizAttempt.course_id == course.id)).all())
    rng = random.Random(f"test-{course.id}-{n}")
    qs = []
    for i, c in enumerate(pick):
        qs += [q for q in _questions_for(db, c, [o for o in concepts if o.id != c.id], rng, short=(i == 0), past=1) if q["kind"] != "slides"]
    return attempt_payload(_new_attempt(db, user, course.id, "test", f"Unit test: {course.unit or course.name}", None, qs))


def classmate_results(db: Session, user: User, course_id: int, qs: list[dict], seed: str) -> list[dict]:
    """The classmates sat the same quiz. Each is good at one kind of question,
    and does better on concepts you've taught them in class."""
    taught = {m["id"]: m["status"] for m in concept_map(db, user.id, course_id)}
    rng = random.Random(seed)
    out = []
    for st in roster(db, user.id):
        pts = 0.0
        for q in qs:
            p = 0.55 + (0.25 if STRENGTH[st["key"]] == q["kind"] else 0) + {"shown": 0.2, "in_progress": 0.1}.get(taught.get(q["concept_id"]), 0)
            if q["type"] == "short":
                pts += 1 if rng.random() < p - 0.1 else 0.5 if rng.random() < p else 0
            else:
                pts += 1 if rng.random() < min(p, 0.97) else 0
        out.append({"key": st["key"], "name": st["name"], "color": st["color"], "score": round(100 * pts / len(qs))})
    return out


@router.post("/quizzes/{attempt_id}/submit")
def submit(attempt_id: int, body: SubmitIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    a = db.get(QuizAttempt, attempt_id)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Quiz not found.")
    if a.score is not None:
        raise HTTPException(409, "You already handed this one in.")
    qs = json.loads(a.questions_json)
    results, pts = [], 0.0
    for i, q in enumerate(qs):
        given = (body.answers.get(str(i)) or "").strip()
        if q["type"] == "short":
            mark = _grade_short(given, q["groups"])
        else:
            mark = "right" if given == q["answer"] else "wrong"
        pts += {"right": 1, "half": 0.5}.get(mark, 0)
        results.append({"id": str(i), "given": given, "mark": mark, "answer": q["answer"], "explain": q["explain"]})
    a.score = round(100 * pts / len(qs))
    mates = classmate_results(db, user, a.course_id, qs, f"{a.id}")
    ranked = sorted([{"key": "you", "name": "You", "score": a.score}] + mates, key=lambda r: -r["score"])
    a.result_json = json.dumps({"score": a.score, "results": results, "classmates": mates, "rank": next(i for i, r in enumerate(ranked, 1) if r["key"] == "you")})
    db.add(a)
    db.commit()
    return attempt_payload(a)


@router.get("/quizzes/{attempt_id}")
def read_attempt(attempt_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    a = db.get(QuizAttempt, attempt_id)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Quiz not found.")
    return attempt_payload(a)


@router.get("/courses/{course_id}/quizzes")
def history(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    from courses import get_owned_course

    course = get_owned_course(course_id, user, db)
    rows = db.exec(
        select(QuizAttempt).where(QuizAttempt.user_id == user.id, QuizAttempt.course_id == course.id, QuizAttempt.score != None)  # noqa: E711
        .order_by(QuizAttempt.created_at.desc())
    ).all()
    return [{"id": r.id, "kind": r.kind, "title": r.title, "score": r.score, "created_at": r.created_at} for r in rows[:20]]
