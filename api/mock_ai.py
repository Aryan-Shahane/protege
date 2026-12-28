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
    r"references|announcements|recap|introduction|overview|homework|exercises?|practice|recall|reminder|today|goals?|"
    r"takeaways?|credits|acknowledg\w*|thank you|thanks|any questions)$|^(slides? (adapted|based)|adapted from|based on)\b",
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
        if re.search(r"[=\[\]{}<>|_^]", line):
            continue  # formulas and code
        if re.search(r"[a-z][A-Z][a-z]+[A-Z]", line):
            continue  # table headers whose cells ran together: "IDLast NameFirst Name"
        if re.match(r"^[A-Z][\w ]{0,20}:\s", line):
            continue  # "Key: Card number", "Example: ..." labels, not topics
        out.append(line)
    return out


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "concept"


def _generic(pages):
    full = "\n".join(t for _, _, t in pages)
    # A deck's first page is its title slide (course name, instructor,
    # credits), not a concept, so skip it when the file has a few pages.
    per_file = Counter(mid for mid, _, _ in pages)
    seen, order, count = set(), [], Counter()
    for mid, page, text in pages:
        if page == 1 and per_file[mid] > 3:
            continue
        for h in _heading_candidates(text):
            k = h.lower()
            if sum(ch.isalpha() for ch in h) < 3:
                continue  # axis labels and variables: "N", "X"
            # "Matrix factorization motivation" is part of "Matrix factorization".
            k = next((o for o in seen if k.startswith(o + " ")), k)
            count[k] += 1
            if k not in seen:
                seen.add(k)
                order.append(h)
    # Slide titles repeat across a topic's slides; one-off lines are often
    # figure labels. Prefer repeated ones when there are enough of them.
    repeated = [h for h in order if count[h.lower()] >= 2]
    names = (repeated if len(repeated) >= 4 else order)[:8]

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
_SETTLE_MORE = "Hm, so is my note right or wrong? And what should it say instead?"
_UNSURE = "Hm, I'll put a question mark next to it for now."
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
    for k in ("settle", "debate"):
        if ctx.get(k):
            state[k] = ctx[k]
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
    if q[0] in ("settle", "debate") and state.get(q[0]):  # the student says the mix-up out loud
        m = state[q[0]]
        pin(state, m["key"], m["label"], q[0], "notes" if q[0] == "settle" else "debate")
    text = q[2]
    build = _BUILDS_ON.get(q[0])
    earlier = (ctx.get("answers") or {}).get(build[0]) if build else None
    if earlier:
        text = build[1].format(q=clip(earlier, 90)) + text
    return {"text": text, "target": q[0], "state": state}


def pin(state, key, label, question, source):
    """Put a mix-up a student just said out loud on the class's mix-up board.
    source: "answer" (caught in your answer), "notes" (read back from the
    class's notes) or "debate" (one student believes it)."""
    board = state.setdefault("board", [])
    if key and not any(e["key"] == key for e in board):
        board.append({"key": key, "label": label, "question": question, "source": source, "status": "open"})


def resolve(state, key, status):
    """cleared: you explained what's right. kept: you went along with it."""
    for e in state.get("board", []):
        if e["key"] == key and e["status"] == "open":
            e["status"] = status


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
    if target == "debate":
        return _debate_reply(ctx, state, answer)

    if copied_ratio(answer, [t for _, _, t in ctx["pages"]]) >= COPIED and target not in state.setdefault("copied", []):
        state["copied"].append(target)
        return {"text": _COPIED, "target": target, "state": state}

    probing = state.pop("probing", None)
    if probing and probing["target"] == target:
        m = next((m for m in ctx["misconceptions"] if m["key"] == probing["key"]), {})
        fix = [p for group in ctx.get("comprehension", []) for p in group if len(p) >= 4]
        verdict = judge_correction(answer, {"patterns": m.get("patterns", []), "fix": fix})
        resolve(state, probing["key"], {"corrected": "cleared", "agreed": "kept"}.get(verdict, "open"))

    miss = _misconception_hit(ctx, answer)
    if miss and miss["key"] not in state["probed"]:
        state["probed"].append(miss["key"])
        pin(state, miss["key"], miss["label"], target, "answer")
        state["probing"] = {"key": miss["key"], "target": target}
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


def judge_correction(answer, mix):
    """How the teacher answered a claim that's a known mix-up.

    "corrected": says it's wrong AND explains the right idea (mentions what the
    concept actually is). "agreed": goes along with it, or repeats it without
    pushing back. "unexplained": pushes back but doesn't say what's right.
    """
    t = norm(answer)
    pushes_back = bool(_CORRECTION.search(answer))
    repeats = any(re.search(p, answer, re.I) for p in mix.get("patterns", []))
    stems = [p.lower()[:-2] if len(p) >= 7 else p.lower() for p in mix.get("fix", [])]  # "repeated" also matches "repeating"
    explains = any(st in t for st in stems) and len(answer.split()) >= 8
    if not pushes_back:
        return "agreed" if repeats or re.search(r"\b(yes|yeah|right|correct|true|exactly)\b", t) else "unexplained"
    return "corrected" if explains or not mix.get("fix") else "unexplained"


def _settle_reply(ctx, state, answer, i):
    """A student read back a mix-up from their notes. A real correction fixes
    it; agreeing keeps it; "no" without the right idea gets one follow-up."""
    m = state.get("settle") or {}
    verdict = judge_correction(answer, m)
    if verdict == "unexplained" and "settle" not in state["followed"]:
        state["followed"].append("settle")
        return {"text": _SETTLE_MORE, "target": "settle", "state": state}
    if verdict == "corrected":
        state.setdefault("settled", []).append(m.get("key"))
    resolve(state, m.get("key"), {"corrected": "cleared", "agreed": "kept"}.get(verdict, "open"))
    ack = {"corrected": _CORRECTED, "agreed": _KEPT}.get(verdict, _UNSURE)
    return _landed(state, ctx["questions"], "settle", ack)


def _debate_reply(ctx, state, answer):
    """Two students disagreed about a common mix-up. You settle it: side with
    the wrong one and the class learns the mix-up from you."""
    d = state.get("debate") or {}
    names = ctx.get("names") or {}
    claimer = names.get(d.get("claimer", ""), "they")
    verdict = judge_correction(answer, d)
    if verdict == "unexplained" and "debate" not in state["followed"]:
        state["followed"].append("debate")
        return {"text": f"But why? {claimer} won't buy it without a reason.", "target": "debate", "state": state}
    state["debate_result"] = {"corrected": "won", "agreed": "lost"}.get(verdict, "unsure")
    resolve(state, d.get("key"), {"won": "cleared", "lost": "kept"}.get(state["debate_result"], "open"))
    state["debate_answer"] = clip(answer, 200)
    ack = {
        "won": f"Ha, told you, {claimer}! That makes sense now.",
        "lost": f"Huh. Okay, {claimer} wins this one, I guess.",
        "unsure": "Hm, we'll have to agree to disagree for now.",
    }[state["debate_result"]]
    return _landed(state, ctx["questions"], "debate", ack)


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
