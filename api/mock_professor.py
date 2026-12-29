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


def _find(ctx, phrases, avoid=(), on_topic=True):
    """The slide sentence that best matches the phrases, and where it is:
    (sentence, material_id, page). With on_topic, only sentences that name
    this concept count, so an answer never drifts onto another idea from the
    same slides."""
    names = [n.lower() for n in [ctx["name"], *ctx["aliases"]]]
    where = {}
    for mid, page, text in ctx.get("pages", []):
        for sen in sentences(text):
            if not on_topic or any(n in sen.lower() for n in names):
                where.setdefault(sen, (mid, page))
    s = best_sentence("\n".join(where), list(phrases), min_words=6)
    if not s or s in avoid:
        return "", None, None
    mid, page = where.get(s, (None, None))
    return clip(s, 240), mid, page


def _from_slides(ctx, phrases, avoid=(), on_topic=True) -> str:
    return _find(ctx, phrases, avoid, on_topic)[0]


_NOISE = re.compile(r"^(page\s*\d+|\d+|slide\s*\d+|lecture\s*\d+.*|[\W\d_]+)$", re.I)


def board_notes(ctx, material_id, page) -> dict | None:
    """What the professor writes on the board for one slide: its title and a
    few short lines, preferring the ones about this concept."""
    text = next((t for mid, pg, t in ctx.get("pages", []) if mid == material_id and pg == page), "")
    if not text:
        return None
    lines = [re.sub(r"\s+", " ", ln).strip(" \u2022-*\u25aa\u25cf") for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not _NOISE.match(ln) and sum(ch.isalpha() for ch in ln) >= 3]
    if not lines:
        return None
    title = next((ln for ln in lines[:4] if 1 <= len(ln.split()) <= 8), ctx["name"])
    names = [n.lower() for n in [ctx["name"], *ctx["aliases"]]]
    body = [ln for ln in lines if ln != title and 3 <= len(ln.split()) <= 22]
    body.sort(key=lambda ln: (not any(n in ln.lower() for n in names), lines.index(ln)))
    picked = sorted(body[:4], key=lines.index)
    return {"title": clip(title, 60), "lines": [clip(ln, 90) for ln in picked] or [clip(ctx["summary"], 120)]}


def _slide(ctx, material_id, page):
    if not material_id or not page:
        return None
    name = next((m for m in [ctx.get("source", {}).get("material")] if m and ctx["source"].get("material_id") == material_id), "")
    return {"material_id": material_id, "page": page, "material": name}


def _flat(groups):
    return [p for g in groups for p in (g if isinstance(g, (list, tuple)) else [g])]


def answers(ctx) -> dict:
    return _answers(ctx)[0]


def _answers(ctx):
    """The professor's answer to each kind of question about this concept, and
    the slide page each answer came from (material_id, page), if any."""
    name, summary = ctx["name"], ctx["summary"] or f"{ctx['name']} is one of the ideas in this unit."
    used = {summary}
    refs = {}
    define = summary
    extra, *ref = _find(ctx, _flat(ctx["comprehension"]) + ctx["aliases"], used)
    if extra and norm(extra) != norm(summary):
        define = f"{summary} In your slides: \u201c{extra}\u201d"
        used.add(extra)
        refs["define"] = ref
    mis = ctx["misconceptions"][0] if ctx["misconceptions"] else None
    distinguish = (
        f"No. That's the most common mix-up: \u201c{mis['label']}.\u201d It isn't right. {summary}"
        if mis
        else f"The key is what makes {name} different: {summary}"
    )
    example, *ref = _find(ctx, ctx["application"], used)
    if example:
        refs["apply"] = ref
    apply = f"Here's one: {example}" if example else f"Think of any study where you measure something and want to know about everyone, not just the people you asked. That's when you need {name.lower()}."
    used.add(example)
    why, *ref = _find(ctx, ctx["reasoning"]["right"], used)
    if why:
        refs["whatif"] = ref
    whatif = f"{why} The reason is in the definition: {summary[0].lower() + summary[1:]}" if why else f"Go back to the definition and change one piece at a time: {summary}"
    used.add(why)
    where, *ref = _find(ctx, ["test", "decide", "evidence", "used", "real", "research", "decision"], used)
    if where:
        refs["transfer"] = ref
    transfer = where or f"Anywhere you draw a conclusion from data you didn't fully collect: medicine, polling, A/B tests. {name} is part of how those decisions get made."
    return {"define": define, "distinguish": distinguish, "apply": apply, "whatif": whatif, "transfer": transfer}, refs


def lecture(ctx) -> list[dict]:
    """The lecture as a script: the professor teaches, and each classmate asks
    the question they care about. Steps: {speaker, text, kind}, and for the
    professor's steps, the slide they're teaching from ({material_id, page})
    and what goes on the board ({title, lines})."""
    a, refs = _answers(ctx)
    qs = {q[0]: q[2] for q in ctx["questions"]}
    src = ctx.get("source") or {}
    intro = f"Today we're covering {ctx['name']}. {ctx['summary']}".strip()
    if src.get("quote"):
        where = f" ({src['material']}, p. {src['page']})" if src.get("material") and src.get("page") else ""
        intro += f" Your slides put it this way{where}: \u201c{clip(src['quote'], 200)}\u201d"
    intro_step = {"speaker": "professor", "kind": "teach", "text": intro}
    if src.get("material_id") and src.get("page"):
        intro_step["slide"] = _slide(ctx, src["material_id"], src["page"])
        intro_step["board"] = board_notes(ctx, src["material_id"], src["page"])
    if not intro_step.get("board"):
        intro_step["board"] = {"title": ctx["name"], "lines": [clip(s, 90) for s in sentences(ctx["summary"])[:3]] or [ctx["name"]]}
    steps = [intro_step]
    for student, key in (("sam", "define"), ("juno", "apply"), ("rafa", "whatif"), ("wren", "transfer")):
        if key == "apply" and ctx["misconceptions"]:
            m = ctx["misconceptions"][0]
            steps.append({"speaker": "professor", "kind": "mistake", "text": f"Before we go on, a mistake I see on every exam: \u201c{m['label']}.\u201d That isn't right. {ctx['summary']}",
                          "board": {"title": "Common mistake", "lines": [m["label"], clip(ctx["summary"], 110)], "struck": 0}})
        steps.append({"speaker": student, "kind": "question", "text": qs.get(key, f"Can you say more about {ctx['name']}?")})
        step = {"speaker": "professor", "kind": "answer", "text": a[key]}
        if key in refs and refs[key][0]:
            step["slide"] = _slide(ctx, *refs[key])
            step["board"] = board_notes(ctx, *refs[key])
        steps.append(step)
    for q in ctx.get("past", [])[:1]:
        how = q["answer"] or a["define"]
        steps.append({"speaker": "professor", "kind": "exam",
                      "text": f"This was on a past exam ({q['label']}): \u201c{clip(q['text'], 260)}\u201d Here's how I'd answer it: {how}",
                      "board": {"title": f"Past exam \u00b7 Q{q['number']}", "lines": [clip(q["text"], 150)]}})
    steps.append({"speaker": "professor", "kind": "wrap", "text": f"That's {ctx['name']}. Questions? Ask now, or take the quiz to check yourself.",
                  "board": {"title": f"Recap: {ctx['name']}", "lines": [clip(s, 90) for s in sentences(ctx["summary"])[:3]] or [ctx["name"]]}})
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
