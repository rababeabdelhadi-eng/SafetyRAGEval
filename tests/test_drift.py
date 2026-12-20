from src.drift import detect_drift, value_units
import pytest

class FakeStore:
    def __init__(self, texts):
        self.texts = texts

    def query(self, question, k=5, doc_id=None):
        text = self.texts.get(doc_id)
        if text is None:
            return []
        return [{"chunk_id": "x", "text": text, "doc_id": doc_id, "page": 1, "score": 0.9}]


def test_value_units_handles_table_layout():
    text = "Allowed input voltage\n–0.3\n3.6\nV"
    assert value_units(text, {"V"}) == {(-0.3, "V"), (3.6, "V")}


def test_changed_voltage_is_flagged_high():
    store = FakeStore({"rev1": "Supply voltage max 3.6 V", "rev2": "Supply voltage max 3.9 V"})
    row = detect_drift(store, "rev1", "rev2", ["Supply voltage"])[0]
    assert row["status"] == "CHANGED"
    assert row["severity"] == "HIGH"
    assert row["removed"] == "3.6 V"
    assert row["added"] == "3.9 V"


def test_identical_revisions_are_unchanged():
    store = FakeStore({"a": "Operating temperature -40 °C to 85 °C", "b": "Operating temperature -40 °C to 85 °C"})
    row = detect_drift(store, "a", "b", ["Operating temperature"])[0]
    assert row["status"] == "UNCHANGED"
    assert row["severity"] == "-"


def test_missing_in_one_revision():
    store = FakeStore({"a": "Supply voltage 3.3 V"})
    row = detect_drift(store, "a", "b", ["Supply voltage"])[0]
    assert row["status"] == "ONLY IN ONE REVISION"


def test_not_found_in_either():
    row = detect_drift(FakeStore({}), "a", "b", ["Supply voltage"])[0]
    assert row["status"] == "NOT FOUND"

def test_unknown_parameter_is_rejected():
    store = FakeStore({})

    with pytest.raises(ValueError, match="Unknown parameter"):
        detect_drift(store, "rev1", "rev2", ["Unknown parameter"])


def test_invalid_k_is_rejected():
    store = FakeStore({})

    with pytest.raises(ValueError, match="k must be positive"):
        detect_drift(store, "rev1", "rev2", ["Supply voltage"], k=0)
