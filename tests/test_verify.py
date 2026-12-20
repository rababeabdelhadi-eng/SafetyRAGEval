
import pytest

from src.verify import (
    assess_risk,
    find_missing,
    parse_verdict,
    verify_claim,
)

EVIDENCE = """Table 5-1. Absolute Maximum Ratings
Parameter Description Min Max Unit
VDDA, VDD3P3 Allowed input voltage –0.3 3.6 V
T Operating temperature –40 — 125 °C
5 Electrical Characteristics"""


def test_matching_quantity_is_not_missing():
    assert find_missing("The maximum input voltage is 3.6 V.", EVIDENCE) == []


def test_wrong_voltage_is_flagged_despite_stray_5_in_text():
    assert find_missing("The maximum input voltage is 5 V.", EVIDENCE) == ["5 V"]


def test_temperature_range_matches_table_layout():
    assert find_missing("Operating temperature is -40 °C to 125 °C", EVIDENCE) == []


def test_numeric_mismatch_overrides_supported_verdict():
    r = assess_risk("SUPPORTED", "The max voltage is 5 V", EVIDENCE)
    assert r["risk"] == "HIGH"
    assert any("disagrees" in x for x in r["risk_reasons"])


def test_clean_supported_claim_is_low_risk():
    assert assess_risk("SUPPORTED", "The max input voltage is 3.6 V", EVIDENCE)["risk"] == "LOW"


def test_absolute_wording_is_medium_risk():
    assert assess_risk("SUPPORTED", "The chip is always reliable", EVIDENCE)["risk"] == "MEDIUM"


def test_parse_verdict_reads_fenced_json():
    raw = '```json\n{"verdict": "SUPPORTED", "evidence_index": 2, "reason": "ok"}\n```'
    r = parse_verdict(raw)
    assert r["verdict"] == "SUPPORTED" and r["evidence_index"] == 2


def test_parse_verdict_falls_back_on_garbage():
    assert parse_verdict("nonsense")["verdict"] == "NOT_ENOUGH_EVIDENCE"


def test_verify_claim_rejects_empty_claim():
    with pytest.raises(ValueError, match="claim"):
        verify_claim(None, "   ")


def test_verify_claim_rejects_non_positive_k():
    with pytest.raises(ValueError, match="k must be positive"):
        verify_claim(None, "maximum voltage", k=0)


def test_parse_verdict_rejects_boolean_evidence_index():
    result = parse_verdict(
        '{"verdict":"SUPPORTED","evidence_index":true,"reason":"ok"}'
    )
    assert result["evidence_index"] is None
