"""Mock evaluator: scores a finished transcript against the concept's rubric.

It is separate from Sam. It never sees Sam's state or tone, only what the
student wrote, and every mark comes with the student's own words as
evidence and a confidence level.
"""
import re

from packs import STOCK_CONTEXTS
from textutil import PARTLY_COPIED, best_sentence, clip, copied_ratio, norm, own_words, sentences

RUBRIC_VERSION = "mock-1.0"


def _answers(messages, *targets):
    return [m["text"] for m in messages if m["role"] == "student" and m["target"] in targets]


def _evidence(texts, phrases):
    joined = "\n".join(texts)
    s = best_sentence(joined, phrases, min_words=4) or (sentences(joined)[0] if sentences(joined) else "")
    return clip(s, 200)


def _dim(mark, confidence, rationale, evidence):
    return {"mark": mark, "confidence": confidence, "rationale": rationale, "evidence": evidence}


def comprehension(ctx, msgs):
    texts = _answers(msgs, "define", "distinguish") or _answers(msgs, "")
    if not texts:
        return _dim("not_yet", "low", "Sam didn't get an explanation of what it is.", "")
    t = norm(" ".join(texts))
    groups = ctx["comprehension"]
    covered = [g for g in groups if any(p.lower() in t for p in g)]
    missing = [g[0] for g in groups if g not in covered]
    ev = _evidence(texts, [p for g in groups for p in g])
    if len(covered) == len(groups):
        return _dim("shown", "high", f"You explained {ctx['name']} correctly, in your own words.", ev)
    if len(groups) > 2 and len(covered) == len(groups) - 1:
        return _dim("shown", "medium", f"Mostly complete. You could also mention: {', '.join(missing)}.", ev)
    if covered:
        return _dim("partial", "medium", f"Part of the idea is there. Missing: {', '.join(missing)}.", ev)
    return _dim("not_yet", "medium", "The explanation didn't include the core idea yet.", ev)


def application(ctx, msgs):
    texts = _answers(msgs, "apply")
    if not texts:
        return _dim("not_yet", "low", "Sam didn't get to an example yet.", "")
    t = " ".join(texts)
    hits = sum(1 for p in ctx["application"] if p.lower() in norm(t))
    concrete = bool(re.search(r"\d", t)) or hits >= 2
    ev = _evidence(texts, ctx["application"] + ctx["aliases"])
    if concrete and len(t.split()) >= 12:
        return _dim("shown", "high", "You set up a concrete case and used the idea on it.", ev)
    if hits or len(t.split()) >= 8:
        return _dim("partial", "medium", "There's an example, but it doesn't show the idea at work yet.", ev)
    return _dim("not_yet", "medium", "The example was too short to show the idea in use.", ev)


def reasoning(ctx, msgs):
    texts = _answers(msgs, "whatif")
    if not texts:
        return _dim("not_yet", "low", "Sam didn't get to the \u201cwhat if\u201d question yet.", "")
    t = norm(" ".join(texts))
    right = any(p in t for p in ctx["reasoning"]["right"])
    wrong = any(p in t for p in ctx["reasoning"]["wrong"])
    ev = _evidence(texts, ctx["reasoning"]["right"] + ctx["reasoning"]["wrong"])
    if right and not wrong:
        return _dim("shown", "high", "You predicted the change correctly and said why.", ev)
    if right and wrong:
        return _dim("partial", "medium", "Your answer mixed the right direction with the wrong one.", ev)
    if wrong:
        return _dim("partial", "medium", "The prediction went the wrong way. Look again at what changes, and why.", ev)
    if "because" in t or "so " in t:
        return _dim("partial", "low", "You reasoned it through, but didn't commit to what changes.", ev)
    return _dim("not_yet", "medium", "The answer didn't say what changes or why.", ev)


def transfer(ctx, msgs):
    texts = _answers(msgs, "apply", "transfer")
    if not texts:
        return _dim("not_yet", "low", "Sam didn't get to a new context yet.", "")
    t = norm(" ".join(texts))
    stock = [w for w in STOCK_CONTEXTS if re.search(rf"\b{re.escape(w)}\b", t)]
    ev = _evidence(texts, ctx["application"] + ctx["aliases"])
    if stock:
        return _dim("partial", "medium", f"Your example used a textbook setup ({stock[0]}). Try one from real life.", ev)
    if len(t.split()) >= 12:
        return _dim("shown", "medium", "You carried the idea into a new context on your own. Medium, because there was only one.", ev)
    return _dim("partial", "low", "There's a hint of a new context, but not enough to judge.", ev)


def evaluate(ctx, messages):
    """Returns {"dims": {C, A, R, T: {...}}, "misconceptions": [...], "rubric_version"}."""
    own, copied_any = _own_words_only(ctx, messages)
    dims = {
        "C": comprehension(ctx, own),
        "A": application(ctx, own),
        "R": reasoning(ctx, own),
        "T": transfer(ctx, own),
    }
    if copied_any:
        full = {"C": comprehension(ctx, messages), "A": application(ctx, messages), "R": reasoning(ctx, messages), "T": transfer(ctx, messages)}
        for d in dims:
            if _RANK[dims[d]["mark"]] < _RANK[full[d]["mark"]]:
                dims[d]["rationale"] += " Parts you copied word for word from your notes weren't counted: say them in your own words."
    found = []
    for m in messages:
        if m["role"] != "student":
            continue
        for mc in ctx["misconceptions"]:
            if mc["key"] in {f["key"] for f in found}:
                continue
            if any(re.search(p, m["text"], re.I) for p in mc["patterns"]):
                found.append({"key": mc["key"], "label": mc["label"], "evidence": clip(m["text"], 200)})
    return {"dims": dims, "misconceptions": found, "rubric_version": RUBRIC_VERSION}


# Which answers each dimension is scored from.
_SCORED_FROM = {"C": ("define", "distinguish"), "A": ("apply",), "R": ("whatif",), "T": ("apply", "transfer")}


def _own_words_only(ctx, messages):
    """Reading your notes back isn't explaining them: answers that are partly
    copied are scored on the words you wrote yourself."""
    sources = [t for _, _, t in ctx.get("pages", [])]
    out, copied_any = [], False
    for m in messages:
        if m["role"] == "student" and sources and copied_ratio(m["text"], sources) >= PARTLY_COPIED:
            copied_any = True
            m = dict(m, text=own_words(m["text"], sources))
        out.append(m)
    return out, copied_any


# ---------------------------------------------------------------- second check (F11)
#
# A challenged mark gets an independent second run. The first pass scores each
# dimension from the answers to its own question; the second reads the whole
# transcript, so credit for an idea stated in the "wrong" answer still counts.

_TARGETS = {"C": "define", "A": "apply", "R": "whatif", "T": "transfer"}
_FNS = {"C": comprehension, "A": application, "R": reasoning, "T": transfer}
_RANK = {"not_yet": 0, "partial": 1, "shown": 2}


def second_check(ctx, messages, dimension, current_mark):
    whole = [dict(m, target=_TARGETS[dimension]) if m["role"] == "student" else m for m in messages]
    r = _FNS[dimension](ctx, whole)
    if _RANK[r["mark"]] > _RANK[current_mark]:
        return {
            "outcome": "changed",
            "mark": r["mark"],
            "note": "A second check read your whole session and found the evidence in another answer. " + r["rationale"],
            "result": r,
        }
    return {
        "outcome": "upheld",
        "mark": current_mark,
        "note": "A second check read your whole session and reached the same result. " + r["rationale"],
        "result": None,
    }
