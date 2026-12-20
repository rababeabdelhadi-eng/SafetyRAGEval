"""Specification drift: compare key parameters between two document revisions."""
from src.verify import NUM_ANY, UNIT_TOKEN, UNIT_WINDOW, normalize

MIN_SCORE = 0.3

PARAMS = {
    "Supply voltage": {"query": "recommended power supply voltage range", "units": {"V"}, "severity": "HIGH"},
    "Absolute maximum ratings": {"query": "absolute maximum ratings allowed input voltage", "units": {"V", "mA", "°C"}, "severity": "HIGH"},
    "Operating temperature": {"query": "operating temperature range", "units": {"°C"}, "severity": "HIGH"},
    "Current consumption": {"query": "current consumption active mode", "units": {"mA", "µA", "uA"}, "severity": "HIGH"},
    "Clock frequency": {"query": "CPU clock frequency", "units": {"MHz", "GHz", "kHz"}, "severity": "MEDIUM"},
    "Wi-Fi RF power": {"query": "Wi-Fi transmit power and sensitivity", "units": {"dBm"}, "severity": "MEDIUM"},
    "Memory size": {"query": "ROM SRAM flash memory size", "units": {"KB", "MB"}, "severity": "MEDIUM"},
}


def value_units(text: str, units: set[str]) -> set[tuple[float, str]]:
    """(value, unit) pairs where a unit from `units` follows the number within a short window."""
    t = normalize(text)
    found = set()
    for m in NUM_ANY.finditer(t):
        u = UNIT_TOKEN.search(t[m.end(): m.end() + UNIT_WINDOW])
        if u and u.group(1) in units:
            found.add((float(m.group()), u.group(1)))
    return found


def _fmt(values) -> str:
    return ", ".join(f"{v:g} {u}" for v, u in sorted(values)) or "-"


def _pages(hits: list[dict]) -> str:
    return ", ".join(str(p) for p in sorted({h["page"] for h in hits})) or "-"



def detect_drift(
    store,
    old_doc: str,
    new_doc: str,
    selected: list[str] | None = None,
    k: int = 3
) -> list[dict]:
    """Compare selected parameters between two document revisions."""

    if not old_doc or not new_doc:
        raise ValueError("Both document IDs are required.")

    if old_doc == new_doc:
        raise ValueError("Choose two different document revisions.")

    if k <= 0:
        raise ValueError("k must be positive.")

    parameters = list(PARAMS) if selected is None else selected

    unknown = set(parameters) - set(PARAMS)

    if unknown:
        raise ValueError(
            f"Unknown parameter: {', '.join(sorted(unknown))}"
        )

    rows = []

    for name in parameters:
        p = PARAMS[name]

        old_hits = [
            h for h in store.query(p["query"], k=k, doc_id=old_doc)
            if h["score"] >= MIN_SCORE
        ]

        new_hits = [
            h for h in store.query(p["query"], k=k, doc_id=new_doc)
            if h["score"] >= MIN_SCORE
        ]

        old_vals = value_units(
            "\n".join(h["text"] for h in old_hits),
            p["units"]
        )

        new_vals = value_units(
            "\n".join(h["text"] for h in new_hits),
            p["units"]
        )

        if not old_hits and not new_hits:
            status = "NOT FOUND"
        elif not old_hits or not new_hits:
            status = "ONLY IN ONE REVISION"
        elif old_vals != new_vals:
            status = "CHANGED"
        else:
            status = "UNCHANGED"

        rows.append({
            "parameter": name,
            "status": status,
            "severity": (
                p["severity"]
                if status in ("CHANGED", "ONLY IN ONE REVISION")
                else "-"
            ),
            "removed": _fmt(old_vals - new_vals),
            "added": _fmt(new_vals - old_vals),
            "old_pages": _pages(old_hits),
            "new_pages": _pages(new_hits),
            "old_hits": old_hits,
            "new_hits": new_hits,
        })

    return rows
