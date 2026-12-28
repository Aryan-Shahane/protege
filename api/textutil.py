"""Small text helpers shared by the mock AI, Sam and the evaluator."""
import re

STOPWORDS = set(
    """a an and are as at be because been but by can could did do does for from had has have how i if in into is it
    its just like may me more most my no not of on or our so some such than that the their them then there these they
    this those to too us very was we were what when where which while who why will with would you your yes ok okay
    also about over under between each per both all any other only same new using use used one two three get got""".split()
)


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 1]


def words(text: str) -> list[str]:
    return re.findall(r"[a-zA-Zα-ω][a-zA-Z0-9α-ω'\-]*", text.lower())


def content_words(text: str) -> list[str]:
    return [w for w in words(text) if w not in STOPWORDS and len(w) > 2]


def contains_any(text: str, phrases) -> bool:
    t = norm(text)
    return any(p.lower() in t for p in phrases)


def best_sentence(text: str, phrases, min_words: int = 1) -> str:
    """The sentence in text that mentions the most of the given phrases."""
    best, score = "", 0
    for s in sentences(text):
        if len(s.split()) < min_words:
            continue
        n = norm(s)
        hits = sum(1 for p in phrases if p.lower() in n)
        if hits > score:
            best, score = s, hits
    return best


def clip(text: str, limit: int = 220) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"
