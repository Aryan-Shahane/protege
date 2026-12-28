"""Rule-based stand-in for the professor in professor mode.

The professor lectures from the concept's summary and your own course
materials, answers the classmates' questions (and yours), and points out a
common mistake. Azure OpenAI replaces this behind ai.get_ai().
"""
import re

from textutil import best_sentence, clip, norm, sentences

PROFESSOR = "Professor Hale"


def _pages_text(ctx) -> str:
    return "\n".join(t for _, _, t in ctx.get("pages", []))


def _from_slides(ctx, phrases, avoid=(), on_topic=True) -> str:
    """The slide sentence that best matches the phrases. With on_topic, only
    sentences that name this concept count, so an answer never drifts onto
    another idea from the same slides."""
    names = [n.lower() for n in [ctx["name"], *ctx["aliases"]]]
    text = _pages_text(ctx)
    if on_topic:
        text = "\n".join(s for s in sentences(text) if any(n in s.lower() for n in names))
    s = best_sentence(text, list(phrases), min_words=6)
    return clip(s, 240) if s and s not in avoid else ""


def _flat(groups):
    return [p for g in groups for p in (g if isinstance(g, (list, tuple)) else [g])]


def answers(ctx) -> dict:
    """The professor's answer to each kind of question about this concept."""
    name, summary = ctx["name"], ctx["summary"] or f"{ctx['name']} is one of the ideas in this unit."
    used = {summary}
    define = summary
    extra = _from_slides(ctx, _flat(ctx["comprehension"]) + ctx["aliases"], used)
    if extra and norm(extra) != norm(summary):
        define = f"{summary} In your slides: \u201c{extra}\u201d"
        used.add(extra)
    mis = ctx["misconceptions"][0] if ctx["misconceptions"] else None
    distinguish = (
        f"No. That's the most common mix-up: \u201c{mis['label']}.\u201d It isn't right. {summary}"
        if mis
        else f"The key is what makes {name} different: {summary}"
    )
    example = _from_slides(ctx, ctx["application"], used)
    apply = f"Here's one: {example}" if example else f"Think of any study where you measure something and want to know about everyone, not just the people you asked. That's when you need {name.lower()}."
    used.add(example)
    why = _from_slides(ctx, ctx["reasoning"]["right"], used)
    whatif = f"{why} The reason is in the definition: {summary[0].lower() + summary[1:]}" if why else f"Go back to the definition and change one piece at a time: {summary}"
    used.add(why)
    where = _from_slides(ctx, ["test", "decide", "evidence", "used", "real", "research", "decision"], used)
    transfer = where or f"Anywhere you draw a conclusion from data you didn't fully collect: medicine, polling, A/B tests. {name} is part of how those decisions get made."
    return {"define": define, "distinguish": distinguish, "apply": apply, "whatif": whatif, "transfer": transfer}


def lecture(ctx) -> list[dict]:
    """The lecture as a script: the professor teaches, and each classmate asks
    the question they care about. Steps: {speaker, text, kind}."""
    a = answers(ctx)
    qs = {q[0]: q[2] for q in ctx["questions"]}
    src = ctx.get("source") or {}
    intro = f"Today we're covering {ctx['name']}. {ctx['summary']}".strip()
    if src.get("quote"):
        where = f" ({src['material']}, p. {src['page']})" if src.get("material") and src.get("page") else ""
        intro += f" Your slides put it this way{where}: \u201c{clip(src['quote'], 200)}\u201d"
    steps = [{"speaker": "professor", "kind": "teach", "text": intro}]
    for student, key in (("sam", "define"), ("juno", "apply"), ("rafa", "whatif"), ("wren", "transfer")):
        if key == "apply" and ctx["misconceptions"]:
            m = ctx["misconceptions"][0]
            steps.append({"speaker": "professor", "kind": "mistake", "text": f"Before we go on, a mistake I see on every exam: \u201c{m['label']}.\u201d That isn't right. {ctx['summary']}"})
        steps.append({"speaker": student, "kind": "question", "text": qs.get(key, f"Can you say more about {ctx['name']}?")})
        steps.append({"speaker": "professor", "kind": "answer", "text": a[key]})
    steps.append({"speaker": "professor", "kind": "wrap", "text": f"That's {ctx['name']}. Questions? Ask now, or take the quiz to check yourself."})
    return steps


_ASK = [
    ("distinguish", r"\b(difference|different|same as|vs\.?|versus|confus|mix)"),
    ("apply", r"\b(example|real life|real-world|instance|like what)"),
    ("whatif", r"\b(what if|why|happen|change|bigger|smaller|increase|decrease)"),
    ("transfer", r"\b(where else|used for|matter|useful|point of|why do we need)"),
]


def answer_question(ctx, text: str) -> str:
    """The professor answers a student's own question."""
    for m in ctx["misconceptions"]:
        if any(re.search(p, text, re.I) for p in m["patterns"]):
            return f"Careful, that's a common mistake: \u201c{m['label']}.\u201d It isn't right. {ctx['summary']}"
    a = answers(ctx)
    for key, pat in _ASK:
        if re.search(pat, text, re.I):
            return a[key]
    words = [w for w in re.findall(r"[a-zA-Z]{5,}", text.lower())]
    found = _from_slides(ctx, words) if words else ""
    if found:
        return f"Good question. Your materials say: \u201c{found}\u201d In short: {ctx['summary']}"
    return f"Good question. Start from the definition: {a['define']}"
