from src.bench import compute_metrics, load_benchmark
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
