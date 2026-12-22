"""Step 2: find the pieces of law most likely to answer a question.

MeaningSearch is what the app uses. KeywordSearch is its backup and the baseline
to compare against, and CombinedSearch merges the two.

Keyword search (BM25): scores a chunk higher when it contains the question's
words, and counts rare words ("cheque") more than common ones ("institution").
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

STOPWORDS = set("a an and are as at be by can do does for from has have how i if in is it me my "
                "of on or that the their they this to was what when will with without you your".split())


def load_chunks():
    return json.loads((Path(__file__).parent / "data/chunks.json").read_text(encoding="utf-8"))


def words(text):
    """Lowercase words, minus filler, with simple endings removed (charges -> charg)."""
    found = re.findall(r"[a-z]+|\d[\d.,]*", text.lower())
    return [re.sub(r"(ings?|ed|es|e|s)$", "", w) if len(w) > 4 else w
            for w in found if w not in STOPWORDS]


class KeywordSearch:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        # The title is repeated so that a match there counts for more.
        docs = [words(f"{c['title']} {c['title']} {c['topic']} {c['text']}") for c in chunks]
        self.counts = [Counter(d) for d in docs]
        self.lengths = [len(d) for d in docs]
        self.average = sum(self.lengths) / len(docs)
        in_docs = Counter(w for c in self.counts for w in c)
        self.rarity = {w: math.log(1 + (len(docs) - n + 0.5) / (n + 0.5))
                       for w, n in in_docs.items()}

    def rank(self, question):
        """Chunk positions, best match first. Chunks sharing no word are left out."""
        scores = []
        for i, count in enumerate(self.counts):
            score = 0
            for w in set(words(question)):
                if count[w]:
                    length = 1 - self.b + self.b * self.lengths[i] / self.average
                    score += self.rarity[w] * count[w] * (self.k1 + 1) / (count[w] + self.k1 * length)
            if score:
                scores.append((score, i))
        return [i for _, i in sorted(scores, key=lambda s: (-s[0], s[1]))]


def find(question, searcher, top=5):
    return [searcher.chunks[i] for i in searcher.rank(question)[:top]]


def add_linked(found, chunks, limit=3):
    """Add regulations that fill in a detail for a section we found.

    The Act often says "the prescribed amount" and a regulation holds the number,
    for example: "For the purposes of section 627.21 of the Act ... $1,500".
    """
    have = {c["id"] for c in found}
    extra = []
    for act in (c for c in found if c["doc"] == "Bank Act"):
        pattern = re.compile(rf"\b{re.escape(act['section'])}(?!\d)[^;.]*? of the Act")
        for c in chunks:
            if c["doc"] != "Bank Act" and c["id"] not in have and pattern.search(c["text"][:300]):
                have.add(c["id"])
                extra.append(c)
    return found + extra[:limit]


class MeaningSearch:
    """Search by meaning. A small model turns text into a list of numbers (an
    "embedding"); texts with similar meaning get similar numbers, so "stolen"
    can match "unauthorized use" even though no word is shared.
    """
    MODEL = "BAAI/bge-small-en-v1.5"

    def __init__(self, chunks, saved=Path(__file__).parent / "data/vectors.npy"):
        import numpy as np
        from fastembed import TextEmbedding
        self.chunks = chunks
        self.model = TextEmbedding(self.MODEL)
        if saved.exists() and len(np.load(saved)) == len(chunks):
            self.vectors = np.load(saved)
        else:
            texts = [f"{c['title']}. {c['topic']}. {c['text']}" for c in chunks]
            self.vectors = np.array(list(self.model.embed(texts)))
            np.save(saved, self.vectors)

    def rank(self, question):
        vector = next(iter(self.model.query_embed(question)))
        return [int(i) for i in (-(self.vectors @ vector)).argsort()]


class CombinedSearch:
    """Merge rankings: a chunk scores 1/(60 + position) in each list, added up."""

    def __init__(self, *searchers):
        self.searchers, self.chunks = searchers, searchers[0].chunks

    def rank(self, question):
        scores = Counter()
        for s in self.searchers:
            for position, i in enumerate(s.rank(question)):
                scores[i] += 1 / (60 + position)
        return [i for i, _ in scores.most_common()]
