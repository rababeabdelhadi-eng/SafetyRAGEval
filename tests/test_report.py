from src.report import _safe, build_report, summarize

EVENTS = [
    {"id": 2, "ts": "2026-12-20 10:00:00", "kind": "verify",
     "subject": "Max voltage is 5 V", "verdict": "SUPPORTED", "risk": "HIGH"},
    {"id": 1, "ts": "2026-12-20 09:00:00", "kind": "verify",
     "subject": "Max voltage is 3.6 V", "verdict": "SUPPORTED", "risk": "LOW"},
]
RUN = {"ts": "2026-12-20 08:00:00", "model": "test-model", "n": 10, "accuracy": 0.9,
       "recall": 1.0, "false_alarm": 0.1, "guard_catches": 2, "unsafe_passes": 0}


def test_summarize_counts_high_risk():
    s = summarize(EVENTS, [RUN])
    assert s["events"] == 2 and s["claims_verified"] == 2 and s["high_risk"] == 1
    assert s["latest_run"] == RUN


def test_report_is_a_pdf():
    assert build_report(EVENTS, [RUN]).startswith(b"%PDF")


def test_report_handles_empty_data():
    assert build_report([], []).startswith(b"%PDF")


def test_report_handles_missing_values_and_nan():
    events = [{"ts": "t", "kind": "verify", "subject": "x", "verdict": None, "risk": float("nan")}]
    run = dict(RUN, accuracy=None, recall=None, false_alarm=None)
    assert build_report(events, [run]).startswith(b"%PDF")


def test_report_handles_special_characters_and_long_text():
    events = [{"ts": "t", "kind": "verify", "subject": "Range –40 °C … 125 °C, 10 Ω " + "A" * 500,
               "verdict": "CONTRADICTED", "risk": "HIGH"}]
    assert build_report(events, []).startswith(b"%PDF")


def test_safe_replaces_unsupported_characters():
    assert _safe("–40 °C") == "-40 °C"
    assert _safe(None) == "-"
    assert len(_safe("x" * 1000, limit=50)) <= 50
