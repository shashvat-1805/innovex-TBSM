"""Small, dependency-free NLP utilities: tokenisation, light stemming and TF-IDF cosine similarity."""
import math
import re
from collections import Counter

STOP = set(
    """a an and are as at be been but by can could do does for from has have how i in into is it its
    of on or our that the their them they this to too was we were what when where which while who will
    with would you your us very more most much many some any each also than then there these those
    such not no yes all just only about over under up down out per via within across using use need
    needs want wants taking take takes get gets make makes current currently""".split()
)


def stem(w: str) -> str:
    for suf in ("ations", "ation", "ings", "ing", "ies", "ers", "ed", "es", "ly", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def tokens(text: str) -> list[str]:
    return [stem(t) for t in re.findall(r"[a-z][a-z0-9/+\-]{1,}", (text or "").lower()) if t not in STOP]


class TfIdf:
    def __init__(self, docs: list[str]):
        self.docs = [Counter(tokens(d)) for d in docs]
        n = len(self.docs) or 1
        df: Counter = Counter()
        for d in self.docs:
            df.update(d.keys())
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(d) for d in self.docs]

    def _vec(self, counts: Counter) -> dict:
        total = sum(counts.values()) or 1
        v = {t: (c / total) * self.idf.get(t, 1.0) for t, c in counts.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {t: x / norm for t, x in v.items()}

    def query(self, text: str) -> list[float]:
        q = self._vec(Counter(tokens(text)))
        return [sum(q[t] * d.get(t, 0) for t in q) for d in self.vecs]


def similarity(a: str, b: str) -> float:
    return TfIdf([b]).query(a)[0]
