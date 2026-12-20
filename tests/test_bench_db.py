from src.bench import _compact_source, compute_metrics, load_benchmark
from src.db import fetch_benchmarks, fetch_events, log_event, save_benchmark


def r(expected, verdict, risk="LOW", missing=None):
    return {"expected": expected, "verdict": verdict, "risk": risk, "missing_numbers": missing or []}


def test_perfect_run():
    m = compute_metrics([
        r("SUPPORTED", "SUPPORTED"),
        r("SUPPORTED", "SUPPORTED"),
        r("CONTRADICTED", "CONTRADICTED", "HIGH"),
        r("NOT_ENOUGH_EVIDENCE", "NOT_ENOUGH_EVIDENCE", "MEDIUM"),
    ])
    assert m["accuracy"] == 1.0 and m["recall"] == 1.0
    assert m["false_alarm"] == 0.0 and m["unsafe_passes"] == 0


def test_unsafe_pass_is_counted():
    m = compute_metrics([r("CONTRADICTED", "SUPPORTED", "LOW")])
    assert m["unsafe_passes"] == 1 and m["recall"] == 0.0


def test_numeric_guard_catch_is_counted():
    m = compute_metrics([r("CONTRADICTED", "SUPPORTED", "HIGH", ["5 V"])])
    assert m["guard_catches"] == 1 and m["recall"] == 1.0 and m["unsafe_passes"] == 0


def test_false_alarm_is_counted():
    m = compute_metrics([r("SUPPORTED", "NOT_ENOUGH_EVIDENCE", "HIGH")])
    assert m["false_alarm"] == 1.0


def test_empty_results():
    m = compute_metrics([])
    assert m["n"] == 0 and m["accuracy"] is None


def test_benchmark_file_is_valid():
    spec = load_benchmark()
    assert len(spec["claims"]) >= 10
    assert all(c["expected"] in {"SUPPORTED", "CONTRADICTED", "NOT_ENOUGH_EVIDENCE"} for c in spec["claims"])


def test_audit_log_roundtrip(tmp_path):
    db = tmp_path / "t.sqlite"
    log_event("verify", "claim A", "SUPPORTED", "LOW", path=db)
    log_event("verify", "claim B", "CONTRADICTED", "HIGH", path=db)
    events = fetch_events(path=db)
    assert len(events) == 2 and events[0]["subject"] == "claim B"


def test_benchmark_save_and_fetch(tmp_path):
    db = tmp_path / "t.sqlite"
    metrics = compute_metrics([r("SUPPORTED", "SUPPORTED")])
    save_benchmark(metrics, [], "test-model", path=db)
    runs = fetch_benchmarks(path=db)
    assert runs[0]["model"] == "test-model" and runs[0]["accuracy"] == 1.0
def test_compute_metrics_keeps_old_keys_and_adds_new_ones():
    m = compute_metrics([r("SUPPORTED", "SUPPORTED")])
    for key in ["n", "accuracy", "recall", "false_alarm", "guard_catches", "unsafe_passes"]:
        assert key in m
    for key in ["hit_rate_at_1", "hit_rate_at_3", "mrr", "groundedness",
                "abstention_accuracy", "latency_avg", "latency_max"]:
        assert key in m


def test_compute_metrics_uses_new_fields():
    results = [
        {**r("SUPPORTED", "SUPPORTED"), "first_relevant_rank": 1, "groundedness": 1.0, "latency_s": 2.0},
        {**r("NOT_ENOUGH_EVIDENCE", "NOT_ENOUGH_EVIDENCE", "MEDIUM"), "latency_s": 4.0},
    ]
    m = compute_metrics(results)
    assert m["mrr"] == 1.0 and m["abstention_accuracy"] == 1.0
    assert m["latency_avg"] == 3.0 and m["latency_max"] == 4.0


def test_compact_source_is_json_safe():
    s = _compact_source({"doc_id": "a.txt", "page": "2", "text": "x", "score": 0.5})
    assert s == {"doc_id": "a.txt", "page": 2, "text": "x", "score": 0.5}


def test_benchmark_save_with_new_metrics(tmp_path):
    db = tmp_path / "t.sqlite"
    results = [{**r("SUPPORTED", "SUPPORTED"), "latency_s": 1.0}]
    save_benchmark(compute_metrics(results), results, "test-model", path=db)
    assert fetch_benchmarks(path=db)[0]["n"] == 1
