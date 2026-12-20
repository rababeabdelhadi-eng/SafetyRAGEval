"""PDF audit report export (built from the audit log and benchmark history)."""
import re
from datetime import datetime, timezone

from fpdf import FPDF

# The built-in PDF fonts only support Latin-1, so map common engineering
# characters to safe equivalents instead of crashing on them.
REPLACEMENTS = {
    "–": "-", "—": "-", "−": "-", "‑": "-",
    "Ω": "ohm", "≤": "<=", "≥": ">=", "≈": "~",
    "’": "'", "‘": "'", "“": '"', "”": '"',
    "…": "...", "•": "-", "→": "->",
}


def _safe(value, limit: int | None = None) -> str:
    """Return text that is safe to print in the PDF."""
    if value is None or (isinstance(value, float) and value != value):
        return "-"
    text = str(value)
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    text = text.encode("latin-1", "replace").decode("latin-1")
    text = " ".join(text.split())
    text = re.sub(r"(\S{60})(?=\S)", r"\1 ", text)  # break very long tokens
    if limit and len(text) > limit:
        text = text[: limit - 3] + "..."
    return text or "-"


def _pct(value) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def summarize(events: list[dict], runs: list[dict]) -> dict:
    """Headline numbers shown at the top of the report."""
    verifs = [e for e in events if e.get("kind") == "verify"]
    return {
        "events": len(events),
        "claims_verified": len(verifs),
        "high_risk": sum(1 for e in verifs if e.get("risk") == "HIGH"),
        "latest_run": runs[0] if runs else None,
    }


def build_report(events: list[dict], runs: list[dict], generated_at: str | None = None) -> bytes:
    """Build the audit report and return it as PDF bytes."""
    summary = summarize(events, runs)
    stamp = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def write(text, style="", size=10, height=5.5):
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, height, _safe(text), new_x="LMARGIN", new_y="NEXT")

    def heading(text):
        pdf.ln(3)
        write(text, "B", 13, 8)

    write("SafetyRAG-Eval - Audit Report", "B", 18, 10)
    write(f"Generated: {stamp} UTC")

    heading("Summary")
    write(f"Audit events: {summary['events']}")
    write(f"Claims verified: {summary['claims_verified']}")
    write(f"High-risk claims: {summary['high_risk']}")
    if summary["high_risk"]:
        write("Manual engineering review is recommended.", "B")

    heading("Latest benchmark run")
    run = summary["latest_run"]
    if run is None:
        write("No benchmark runs recorded.")
    else:
        write(f"Run time: {run.get('ts')} UTC | Model: {run.get('model')} | Claims: {run.get('n')}")
        write(
            f"Accuracy: {_pct(run.get('accuracy'))} | Recall: {_pct(run.get('recall'))} | "
            f"False alarms: {_pct(run.get('false_alarm'))}"
        )
        write(
            f"Unsafe passes: {run.get('unsafe_passes')} | "
            f"Numeric-guard catches: {run.get('guard_catches')}"
        )

    heading("High-risk claims")
    high = [e for e in events if e.get("kind") == "verify" and e.get("risk") == "HIGH"]
    if not high:
        write("None recorded.")
    for e in high[:25]:
        write(f"{_safe(e.get('ts'))} UTC | {_safe(e.get('verdict'))}", "B")
        write(_safe(e.get("subject"), 300))
        pdf.ln(1)

    heading("Recent audit log (latest 50)")
    if not events:
        write("No audit events recorded.")
    for e in events[:50]:
        write(
            f"{_safe(e.get('ts'))} UTC | {_safe(str(e.get('kind')).title())} | "
            f"Verdict: {_safe(e.get('verdict'))} | Risk: {_safe(e.get('risk'))}",
            "B",
        )
        write(_safe(e.get("subject"), 300))
        pdf.ln(1)

    return bytes(pdf.output())
