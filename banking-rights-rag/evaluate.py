"""Step 4: measure the search. How often is a right section in the top 1, 3 and 5?"""
import json
from pathlib import Path

from search import CombinedSearch, KeywordSearch, MeaningSearch, load_chunks


def key(chunk):
    return f"{chunk['doc'][0]} {chunk['section']}"  # "B 627.33" = Bank Act, "F 5" = regulations


def first_hit(ranking, chunks, right):
    """Position (1 = top) of the first chunk from a right section, or None."""
    return next((n for n, i in enumerate(ranking, 1) if key(chunks[i]) in right), None)


def evaluate(searcher, questions):
    return [first_hit(searcher.rank(q["q"]), searcher.chunks, q["sections"]) for q in questions]


if __name__ == "__main__":
    questions = json.loads((Path(__file__).parent / "questions.json").read_text())
    chunks = load_chunks()
    keyword, meaning = KeywordSearch(chunks), MeaningSearch(chunks)
    results = {"keyword": evaluate(keyword, questions), "meaning": evaluate(meaning, questions),
               "both": evaluate(CombinedSearch(keyword, meaning), questions)}
    print("Position of the first right section (- = never found)")
    print("  ".join(f"{name:>7}" for name in results))
    for n, q in enumerate(questions):
        print("  ".join(f"{hits[n] or '-':>7}" for hits in results.values()), "", q["q"])
    for name, hits in results.items():
        counts = [sum(h is not None and h <= top for h in hits) for top in (1, 3, 5)]
        print(f"{name}: top 1: {counts[0]}, top 3: {counts[1]}, top 5: {counts[2]}, of {len(hits)}")
