
from src.qa import clean_answer, answer_question
from src.qa import validate_citations


def test_valid_citations_are_accepted():
    answer = "Maximum voltage is 3.3 V [1]."
    assert validate_citations(answer, 2) == answer


def test_invalid_citation_is_rejected():
    answer = "Maximum voltage is 3.3 V [3]."
    assert validate_citations(answer, 2) == "Not found in the provided documents."


def test_multiple_valid_citations_are_accepted():
    answer = "Voltage is 3.3 V [1] and current is 2 A [2]."
    assert validate_citations(answer, 2) == answer

def test_fullwidth_citations_are_normalized():
    assert clean_answer("The value is 45 kΩ【1】.") == "The value is 45 kΩ[1]."


def test_special_hyphen_and_spaces_are_normalized():
    assert clean_answer("pull\u2011up is 1200\u202fmA") == "pull-up is 1200 mA"


def test_plain_text_is_unchanged():
    assert clean_answer("Not found in the provided documents.") == "Not found in the provided documents."


class FakeStore:
    def __init__(self, hits):
        self.hits = hits
        self.called = False

    def query(self, question, k=5):
        self.called = True
        return self.hits


def test_no_hits_returns_not_found():
    store = FakeStore([])

    result = answer_question(store, "What is the maximum voltage?")

    assert result["answer"] == "Not found in the provided documents."
    assert result["sources"] == []
    assert store.called


def test_weak_hits_are_filtered_out():
    store = FakeStore([
        {
            "doc_id": "spec_a",
            "page": 1,
            "text": "Maximum voltage is 3.3 V.",
            "score": 0.2,
        }
    ])

    result = answer_question(store, "What is the maximum voltage?")

    assert result["answer"] == "Not found in the provided documents."
    assert result["sources"] == []
