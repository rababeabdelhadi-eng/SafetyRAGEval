"""Evidence traceability: helpers, answer_question and verify_claim results."""
import sys
import types

from src.evidence import build_evidence, cited_numbers, format_citation
from src.qa import answer_question
from src.verify import verify_claim


class FakeStore:
    def __init__(self, hits):
        self.hits = hits

    def query(self, question, k=5):
        return self.hits


HITS = [
    {"chunk_id": "c1", "doc_id": "esp32.pdf", "page": 12, "text": "VDD3P3 absolute maximum is 3.6 V.", "score": 0.9},
    {"chunk_id": "c2", "doc_id": "esp32.pdf", "page": 30, "text": "Operating temperature is -40 to 85 C.", "score": 0.7},
]


def fake_llm(monkeypatch, reply):
    module = types.ModuleType("src.llm")
    module.chat = lambda system, user: reply
    monkeypatch.setitem(sys.modules, "src.llm", module)


# ---- helpers

def test_format_citation_with_page():
    assert format_citation("esp32.pdf", 12) == "esp32.pdf, p.12"


def test_format_citation_without_page_or_document():
    assert format_citation("esp32.pdf", None) == "esp32.pdf"
    assert format_citation(None, 3) == "unknown document, p.3"


def test_cited_numbers():
    assert cited_numbers("A [1] and B [2], again [1].") == {1, 2}
    assert cited_numbers("No citations here.") == set()
    assert cited_numbers(None) == set()


def test_build_evidence_fields_and_cited_flags():
    items = build_evidence(HITS, cited={2})
    assert [i["index"] for i in items] == [1, 2]
    assert items[0]["doc_id"] == items[0]["doc_name"] == "esp32.pdf"
    assert items[0]["page"] == 12
    assert items[0]["chunk_id"] == "c1"
    assert items[0]["score"] == 0.9
    assert items[0]["citation"] == "esp32.pdf, p.12"
    assert items[0]["cited"] is False
    assert items[1]["cited"] is True


def test_build_evidence_tolerates_missing_keys_and_empty_input():
    items = build_evidence([{"doc_id": "a.pdf", "page": 1, "text": "x", "score": 0.5}])
    assert items[0]["chunk_id"] is None
    assert build_evidence([]) == []
    assert build_evidence(None) == []


# ---- answer_question

def test_answer_includes_evidence_and_keeps_old_keys(monkeypatch):
    fake_llm(monkeypatch, "The maximum is 3.6 V [1].")
    result = answer_question(FakeStore(HITS), "max voltage?")
    assert result["answer"] == "The maximum is 3.6 V [1]."
    assert result["sources"] == HITS
    assert [e["cited"] for e in result["evidence"]] == [True, False]
    assert result["evidence"][0]["citation"] == "esp32.pdf, p.12"


def test_answer_with_invalid_citation_marks_nothing_cited(monkeypatch):
    fake_llm(monkeypatch, "The maximum is 3.6 V [9].")
    result = answer_question(FakeStore(HITS), "max voltage?")
    assert result["answer"] == "Not found in the provided documents."
    assert [e["cited"] for e in result["evidence"]] == [False, False]


def test_answer_without_hits_has_empty_evidence():
    result = answer_question(FakeStore([]), "anything?")
    assert result["sources"] == []
    assert result["evidence"] == []


# ---- verify_claim

def test_verify_includes_evidence_and_keeps_old_keys(monkeypatch):
    fake_llm(monkeypatch, '{"verdict": "SUPPORTED", "evidence_index": 1, "reason": "Matches."}')
    result = verify_claim(FakeStore(HITS), "VDD3P3 absolute maximum is 3.6 V")
    for key in ("claim", "sources", "verdict", "evidence_index", "reason", "risk",
                "missing_numbers", "risky_words", "risk_reasons"):
        assert key in result
    assert result["verdict"] == "SUPPORTED"
    assert [e["cited"] for e in result["evidence"]] == [True, False]
    assert result["evidence"][0]["text"] == HITS[0]["text"]


def test_verify_invalid_evidence_index_marks_nothing_cited(monkeypatch):
    fake_llm(monkeypatch, '{"verdict": "SUPPORTED", "evidence_index": 7, "reason": "x"}')
    result = verify_claim(FakeStore(HITS), "VDD3P3 absolute maximum is 3.6 V")
    assert result["verdict"] == "NOT_ENOUGH_EVIDENCE"
    assert [e["cited"] for e in result["evidence"]] == [False, False]


def test_verify_without_hits_has_empty_evidence():
    result = verify_claim(FakeStore([]), "VDD3P3 absolute maximum is 3.6 V")
    assert result["evidence"] == []
    assert result["verdict"] == "NOT_ENOUGH_EVIDENCE"
