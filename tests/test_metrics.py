import pytest

from src.metrics import (
    first_relevant_rank,
    groundedness,
    numbers_in,
    question_metrics,
    reciprocal_rank,
    summarize,
)

CLAIM = "The supply voltage range is 1.8 V to 3.6 V."


def test_numbers_in_handles_dashes_and_thousands():
    assert numbers_in("-40 \u00b0C to 85 \u00b0C, 1,200 Hz, 3.6 V") == {40.0, 85.0, 1200.0, 3.6}
    assert numbers_in("\u221240 \u00b0C") == {40.0}  # unicode minus


def test_rank_second_chunk_is_first_relevant():
    sources = [
        {"text": "Core regulator is 1.2 V.", "score": 0.9},
        {"text": "The range is 1.8 V to 3.6 V.", "score": 0.8},
    ]
    assert first_relevant_rank(CLAIM, sources) == 2


def test_rank_sorts_by_score_first():
    sources = [
        {"text": "The range is 1.8 V to 3.6 V.", "score": 0.4},
        {"text": "Nothing useful here.", "score": 0.9},
    ]
    assert first_relevant_rank(CLAIM, sources) == 2


def test_rank_needs_all_numbers_in_one_chunk():
    sources = [{"text": "Minimum is 1.8 V.", "score": 0.9}]
    assert first_relevant_rank(CLAIM, sources) == 0


def test_rank_none_when_claim_has_no_numbers():
    assert first_relevant_rank("The device is always safe.", [{"text": "x", "score": 1}]) is None


def test_reciprocal_rank():
    assert reciprocal_rank(1) == 1.0
    assert reciprocal_rank(2) == 0.5
    assert reciprocal_rank(0) == 0.0


def test_groundedness_fully_grounded():
    evidence = [{"text": "The supply range is 1.8 V to 3.6 V."}]
    assert groundedness("Supply range 1.8 V to 3.6 V", evidence) == 1.0


def test_groundedness_partly_grounded():
    # items: 5.5, supply, maximum -> only "supply" is in the evidence
    assert groundedness("Supply 5.5 V maximum", [{"text": "Supply 3.6 V"}]) == pytest.approx(1 / 3)


def test_groundedness_ignores_generic_words():
    assert groundedness("The sources state 3.6 V.", [{"text": "3.6 V"}]) == 1.0


def test_groundedness_none_without_evidence_or_content():
    assert groundedness("Supply 3.6 V", []) is None
    assert groundedness("OK.", [{"text": "Supply 3.6 V"}]) is None


def test_question_metrics_only_ranks_supported_claims():
    sources = [{"text": "The range is 1.8 V to 3.6 V.", "score": 0.8}]
    supported = question_metrics({"expected": "SUPPORTED", "claim": CLAIM, "sources": sources, "reason": ""})
    contradicted = question_metrics({"expected": "CONTRADICTED", "claim": CLAIM, "sources": sources, "reason": ""})
    assert supported["first_relevant_rank"] == 1
    assert contradicted["first_relevant_rank"] is None


def test_summarize_known_values():
    results = [
        {"expected": "SUPPORTED", "verdict": "SUPPORTED", "first_relevant_rank": 1, "groundedness": 1.0, "latency_s": 1.0},
        {"expected": "SUPPORTED", "verdict": "SUPPORTED", "first_relevant_rank": 2, "groundedness": 0.5, "latency_s": 3.0},
        {"expected": "SUPPORTED", "verdict": "SUPPORTED", "first_relevant_rank": 0, "groundedness": None, "latency_s": 2.0},
        {"expected": "NOT_ENOUGH_EVIDENCE", "verdict": "NOT_ENOUGH_EVIDENCE", "first_relevant_rank": None, "groundedness": 0.0},
        {"expected": "NOT_ENOUGH_EVIDENCE", "verdict": "SUPPORTED", "first_relevant_rank": None, "groundedness": None, "latency_s": 4.0},
    ]
    s = summarize(results)
    assert s["hit_rate_at_1"] == pytest.approx(1 / 3)
    assert s["hit_rate_at_3"] == pytest.approx(2 / 3)
    assert s["mrr"] == pytest.approx(0.5)          # (1 + 0.5 + 0) / 3
    assert s["groundedness"] == pytest.approx(0.5)  # (1.0 + 0.5 + 0.0) / 3
    assert s["abstention_accuracy"] == 0.5
    assert s["latency_avg"] == pytest.approx(2.5)   # (1 + 3 + 2 + 4) / 4
    assert s["latency_max"] == 4.0


def test_summarize_empty_and_old_format_results():
    assert all(v is None for v in summarize([]).values())
    old = summarize([{"expected": "SUPPORTED", "verdict": "SUPPORTED"}])
    assert old["mrr"] is None and old["groundedness"] is None and old["latency_avg"] is None
