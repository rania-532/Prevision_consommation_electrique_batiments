from pathlib import Path

from maintai.llm import extract_incident
from maintai.rag.index import Index, chunk_corpus

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
GOOD = '{"machine": "presse 3", "symptome": "chauffe", "urgence": "haute"}'


def test_invalid_answer_is_retried_once():
    answers = iter(['{"machine": "presse 3"}', GOOD])
    assert extract_incident("x", lambda p, s: next(answers)).urgence == "haute"


def test_search_finds_vibration_procedure():
    index = Index(chunk_corpus(CORPUS))
    sources = [c.source for c, _ in index.search("vibration supérieure à 15 mm/s", 3)]
    assert "procedure_vibration.md" in sources
