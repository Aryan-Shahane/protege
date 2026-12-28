"""Mock AI: rule-based stand-ins for the Azure OpenAI calls.

Everything here is deterministic so the app can be built, tested and demoed
without API keys. Each function has the same inputs and outputs the real
model calls will have (see ai.py).
"""
import re
from collections import Counter

from packs import PACKS
from textutil import COPIED, best_sentence, clip, content_words, copied_ratio, norm, sentences

# Lines that look like slide titles but aren't concepts.
_SKIP_HEADINGS = re.compile(
    r"^(lecture|week|chapter|unit|section|part|slide)\b|^(outline|agenda|summary|review|examples?|questions?|"
    r"references|announcements|recap|introduction|overview|homework|exercises?|practice)$",
    re.I,
)


# ---------------------------------------------------------------- extraction

def extract_concepts(pages):
    """Turn course materials into a concept map.

    pages: list of (material_id, page_number, text).
    Returns {"pack_key", "groups": [labels], "concepts": [...]}, where each
    concept has key, name, summary, group, prereqs (keys), keywords and
    source {material_id, page, quote}.
    """
    full = "\n".join(t for _, _, t in pages)
    if not full.strip():
        return {"pack_key": "", "groups": [], "concepts": []}

    pack = _match_pack(full)
    if pack:
        return _from_pack(pack, pages)
    return _generic(pages)


def _match_pack(text):
    t = norm(text)
    for pack in PACKS:
        hits = sum(1 for c in pack["concepts"] if any(a in t for a in c["aliases"]))
        if hits >= 3:
            return pack
    return None


def _find_source(pages, phrases):
    for material_id, page, text in pages:
        quote = best_sentence(text, phrases, min_words=6)
        if quote:
            return {"material_id": material_id, "page": page, "quote": clip(quote, 240)}
    return None


def _from_pack(pack, pages):
    full = norm("\n".join(t for _, _, t in pages))
    present = [c for c in pack["concepts"] if any(a in full for a in c["aliases"])]
    keys = {c["key"] for c in present}
    concepts = []
    for c in present:
        concepts.append(
            {
                "key": c["key"],
                "name": c["name"],
                "summary": c["summary"],
                "group": c["group"],
                "prereqs": [p for p in c["prereqs"] if p in keys],
                "keywords": [],
                "source": _find_source(pages, c["aliases"]),
            }
        )
    return {"pack_key": pack["key"], "groups": pack["groups"], "concepts": concepts}


def _heading_candidates(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip().rstrip(":").strip()
        n_words = len(line.split())
        if not (1 <= n_words <= 7) or len(line) > 60:
            continue
        if line.endswith((".", "?", "!", ",")) or not line[0].isupper():
            continue
        if sum(ch.isdigit() for ch in line) > len(line) / 3 or _SKIP_HEADINGS.search(line):
            continue
        out.append(line)
    return out


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "concept"


def _generic(pages):
    full = "\n".join(t for _, _, t in pages)
    seen, names = set(), []
    for h in _heading_candidates(full):
        k = h.lower()
        if k not in seen:
            seen.add(k)
            names.append(h)
    names = names[:8]

    # Fall back to the most frequent meaningful words if nothing looks like a heading.
    if not names:
        common = [w for w, _ in Counter(content_words(full)).most_common(6)]
        names = [w.capitalize() for w in common]

    concepts, prev = [], None
    for i, name in enumerate(names):
        body = _text_after(full, name)
        summary = next((s for s in sentences(body) if len(s.split()) >= 6), "")
        kws = [w for w, _ in Counter(w for w in content_words(body) if w not in name.lower()).most_common(6)]
        concepts.append(
            {
                "key": _slug(name),
                "name": name,
                "summary": clip(summary, 200),
                "group": i // 2,
                "prereqs": [prev] if prev else [],
                "keywords": kws,
                "source": _find_source(pages, [name.lower()] + kws[:2]),
            }
        )
        prev = _slug(name)
    groups = [f"Part {g + 1}" for g in range((len(concepts) + 1) // 2)]
    return {"pack_key": "", "groups": groups, "concepts": concepts}


def _text_after(full, heading, limit=1200):
    idx = full.find(heading)
    if idx < 0:
        return ""
    return full[idx + len(heading): idx + len(heading) + limit]


# ------------------------------------------------------------- explanations

def explain(ctx):
    """F4 · A short explanation grounded in the student's own materials."""
    text = ctx["summary"] or f"{ctx['name']} is one of the concepts in your materials."
    quote = ctx["source"]["quote"]
    if not quote:
        for _, _, page_text in ctx["pages"]:
            quote = best_sentence(page_text, ctx["aliases"], min_words=6)
            if quote:
                break
    return {"text": text, "quote": clip(quote, 260) if quote else "", "source": ctx["source"]}


# ---------------------------------------------------------------------- Sam
#
# Sam is a curious classmate, not a tutor. Sam asks, follows up and gets
# confused in realistic ways, but never says whether an answer is right.

_ACKS = ["Oh, okay.", "Hm, I think I see.", "That helps.", "Okay, that makes sense so far.", "Got it, I think."]
_MORE = [
    "Can you say a bit more? I don't quite follow yet.",
    "Wait, can you explain that a different way?",
    "Sorry, I'm still fuzzy on that part. What do you mean?",
]
_DONE = "We all get it now. Thanks, teacher! End the session whenever you're ready."
_COPIED = "That sounds word for word like the notes. Can you say it the way you'd explain it to us?"
_CORRECTED = "Oh! Good thing I asked. I'm fixing my notes."
_KEPT = "Okay, I'll keep it in my notes then."
_SETTLE_MORE = "Hm, so is my note right or wrong? And what should it say?"
# Words that signal the teacher is correcting a claim rather than agreeing with it.
_CORRECTION = re.compile(r"\b(no|nope|not|isn'?t|aren'?t|doesn'?t|don'?t|wrong|incorrect|false|actually|mistake|careful|misconception)\b", re.I)

# When a student is called on after you've answered someone else, they build
# on what you said: the order you call on them changes the conversation.
_BUILDS_ON = {
    "distinguish": ("define", "You said \u201c{q}\u201d. "),
    "apply": ("define", "So if it's \u201c{q}\u201d... "),
    "whatif": ("apply", "Okay, take your example: \u201c{q}\u201d. "),
    "transfer": ("apply", "You used \u201c{q}\u201d as an example. "),
}


def sam_open(ctx):
    """The first question and the starting state. If the class remembers a
    prerequisite you taught, they bring it up first."""
    state = {"i": 0, "asked": [0], "followed": [], "probed": [], "done": False}
    if ctx.get("settle"):
        state["settle"] = ctx["settle"]
    q = ctx["questions"][0]
    text = q[2]
    r = ctx.get("recall")
    if r:
        example = f" And your example: \u201c{clip(r['example'], 90)}\u201d" if r.get("example") else ""
        text = f"We remember {r['concept']}! You told us: \u201c{clip(r['quote'], 120)}\u201d{example} So, next one: {q[2]}"
    return {"text": text, "target": q[0], "state": state}


def asked(state):
    """Indices of questions already asked (older sessions only stored i)."""
    if "asked" in state:
        return state["asked"]
    return list(range((state.get("i") or 0) + 1))


def sam_call(ctx, state, idx):
    """The teacher called on a student: they ask their question."""
    state["asked"] = asked(state) + [idx]
    state["i"] = idx
    q = ctx["questions"][idx]
    text = q[2]
    build = _BUILDS_ON.get(q[0])
    earlier = (ctx.get("answers") or {}).get(build[0]) if build else None
    if earlier:
        text = build[1].format(q=clip(earlier, 90)) + text
    return {"text": text, "target": q[0], "state": state}


def _misconception_hit(ctx, text):
    for m in ctx["misconceptions"]:
        for pat in m["patterns"]:
            if re.search(pat, text, re.I):
                return m
    return None


def sam_reply(ctx, state, answer):
    """Sam's next message after the student's answer."""
    qs = ctx["questions"]
    if state.get("done"):
        return {"text": "We're good! Hit End & see feedback when you're ready.", "target": "", "state": state}

    i = state.get("i")
    if i is None:  # nobody has the floor: wait for the teacher to call on someone
        return {"text": "Hands are up! Call on someone to keep going.", "target": "", "state": state}
    target = qs[i][0]

    if target == "settle":
        return _settle_reply(ctx, state, answer, i)

    if copied_ratio(answer, [t for _, _, t in ctx["pages"]]) >= COPIED and target not in state.setdefault("copied", []):
        state["copied"].append(target)
        return {"text": _COPIED, "target": target, "state": state}

    miss = _misconception_hit(ctx, answer)
    if miss and miss["key"] not in state["probed"]:
        state["probed"].append(miss["key"])
        return {"text": miss["probe"], "target": target, "state": state}

    if len(answer.split()) < 6 and target not in state["followed"]:
        state["followed"].append(target)
        return {"text": _MORE[len(state["followed"]) % len(_MORE)], "target": target, "state": state}

    return _landed(state, qs, target, _ACKS[i % len(_ACKS)])


def _landed(state, qs, target, ack):
    """Answer landed: the asker thanks you, and the rest raise their hands."""
    state["asked"] = asked(state)
    if len(state["asked"]) >= len(qs):
        state["done"] = True
        state["i"] = None
        return {"text": _DONE, "target": "", "state": state}
    state["i"] = None
    return {"text": ack, "target": target, "state": state}


def _settle_reply(ctx, state, answer, i):
    """A student read back a mix-up from their notes. Correcting it fixes it;
    agreeing keeps it in their notes."""
    corrected = bool(_CORRECTION.search(answer))
    if len(answer.split()) < 6 and "settle" not in state["followed"]:
        state["followed"].append("settle")
        return {"text": _SETTLE_MORE, "target": "settle", "state": state}
    m = state.get("settle") or {}
    if corrected:
        state.setdefault("settled", []).append(m.get("key"))
    return _landed(state, ctx["questions"], "settle", _CORRECTED if corrected else _KEPT)


def hint(ctx, state):
    """A nudge from the student's own materials for the current question."""
    qs = ctx["questions"]
    target = qs[min(state.get("i") or 0, len(qs) - 1)][0]
    phrases = ctx["aliases"] + [w for group in ctx["comprehension"] for w in group]
    for material_id, page, text in ctx["pages"]:
        s = best_sentence(text, phrases, min_words=6)
        if s:
            name = ctx["source"]["material"] or "your materials"
            return {"text": f"Your materials say: \u201c{clip(s, 240)}\u201d Try putting that in your own words.", "target": target, "page": page, "material": name}
    if ctx["summary"]:
        return {"text": f"Start from the core idea: {ctx['summary']}", "target": target, "page": None, "material": ""}
    return {"text": "Start with what it is, then give Sam an example.", "target": target, "page": None, "material": ""}
