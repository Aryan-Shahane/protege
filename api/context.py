"""Everything the AI needs to know about one concept.

Builds the same context for Sam, the evaluator and explanations, whether
the concept comes from a curated pack or from the generic extractor.
"""
from sqlmodel import Session

from materials import course_pages
from models import Concept, Material
from packs import pack_concept


def _generic_questions(name: str):
    return [
        ("define", "Define it in your own words", f"What is {name}, in your own words?"),
        ("distinguish", "Tell it apart from a common mix-up", f"What do people usually get wrong about {name}?"),
        ("apply", "Use it in a new, real example", f"Can you give me a real example of {name}?"),
        ("whatif", "What changes, and why", f"If one part of {name} changed, what would happen? Walk me through why."),
        ("transfer", "Where else it shows up", f"Where else would {name} show up, outside this class?"),
    ]


RECHECK_QUESTIONS = ("define", "apply")


def concept_context(session: Session, concept: Concept, kind: str = "teach") -> dict:
    pc = pack_concept(concept.pack_key, concept.key) if concept.pack_key else None
    keywords = [k for k in concept.keywords.split(",") if k]
    source_name = ""
    if concept.source_material_id:
        m = session.get(Material, concept.source_material_id)
        source_name = m.filename if m else ""

    ctx = {
        "concept_id": concept.id,
        "name": concept.name,
        "summary": concept.summary,
        "from_pack": bool(pc),
        "aliases": pc["aliases"] if pc else [concept.name.lower()],
        "questions": _for_kind(pc["questions"] if pc else _generic_questions(concept.name), kind),
        "misconceptions": pc["misconceptions"] if pc else [],
        "comprehension": pc["comprehension"] if pc else [[k] for k in keywords[:4]] or [[concept.name.lower()]],
        "application": pc["application"] if pc else keywords,
        "reasoning": pc["reasoning"] if pc else {"right": ["because", "so ", "therefore", "which means", "since"], "wrong": []},
        "keywords": keywords,
        "links": list(pc.get("links", [])) if pc else [],
        "source": {
            "material_id": concept.source_material_id,
            "material": source_name,
            "page": concept.source_page,
            "quote": concept.source_quote,
        },
        "pages": course_pages(session, concept.course_id),
    }
    return ctx


def _for_kind(questions, kind):
    if kind != "recheck":
        return questions
    return [q for q in questions if q[0] in RECHECK_QUESTIONS]


def for_session(ctx: dict, state: dict, names: dict | None = None) -> dict:
    """Add what's specific to one class: a mix-up a student reads back from
    their notes (right after the opening question) and a debate between two
    students (before the last question)."""
    names = names or {}
    m = state.get("settle")
    if m and not any(q[0] == "settle" for q in ctx["questions"]):
        where = "earlier" if m.get("same") else f"when we did {m['concept']}"
        text = f"Wait, I wrote this down {where}: \u201c{m['label']}.\u201d That's right, isn't it?"
        ctx["questions"] = ctx["questions"][:1] + [("settle", "Settle a mix-up from the class's notes", text)] + ctx["questions"][1:]
    d = state.get("debate")
    if d and not any(q[0] == "debate" for q in ctx["questions"]):
        claimer = names.get(d["claimer"], d["claimer"].capitalize())
        text = f"{claimer} thinks \u201c{d['label']}.\u201d I say that's wrong. Who's right, and why?"
        ctx["questions"] = ctx["questions"][:-1] + [("debate", "Settle a debate between classmates", text)] + ctx["questions"][-1:]
    ctx["names"] = names
    return ctx
