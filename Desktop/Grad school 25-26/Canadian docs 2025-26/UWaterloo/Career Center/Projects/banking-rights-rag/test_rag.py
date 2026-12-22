import json
from pathlib import Path
from types import SimpleNamespace

from answer import ask, build_prompt, cited
from evaluate import key
from search import CombinedSearch, KeywordSearch, add_linked, find, load_chunks

CHUNKS = load_chunks()


def test_every_expected_section_exists():
    known = {key(c) for c in CHUNKS}
    for q in json.loads((Path(__file__).parent / "questions.json").read_text()):
        assert set(q["sections"]) <= known, q["q"]


def test_search_finds_exact_words():
    assert find("prepaid payment product expiry date", KeywordSearch(CHUNKS))[0]["section"] == "627.38"


def test_search_with_no_match_returns_nothing():
    assert find("zebra", KeywordSearch(CHUNKS)) == []


def test_linked_regulation_brings_in_the_amount():
    act = [c for c in CHUNKS if c["section"] == "627.21"]
    assert any("$1,500" in c["text"] for c in add_linked(act, CHUNKS))


def test_combined_ranking_rewards_agreement():
    a = SimpleNamespace(chunks=[0, 1, 2], rank=lambda q: [0, 1, 2])
    b = SimpleNamespace(chunks=[0, 1, 2], rank=lambda q: [1, 2, 0])
    assert CombinedSearch(a, b).rank("x")[0] == 1


def test_made_up_citations_are_caught():
    assert cited("Yes [1]. Up to $50 [2, 9].", [{}, {}]) == ([1, 2], [9])


def test_model_gets_rules_question_and_sources():
    calls = {}
    client = SimpleNamespace(models=SimpleNamespace(
        generate_content=lambda **k: calls.update(k) or SimpleNamespace(text="No [1].")))
    assert ask("Do cards expire?", CHUNKS[:1], client) == "No [1]."
    assert calls["contents"] == build_prompt("Do cards expire?", CHUNKS[:1])
    assert "only the numbered sources" in calls["config"].system_instruction
