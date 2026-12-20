"""Small benchmark: labelled claims run through the full verifier."""
import json
import time
from pathlib import Path

from src.ingest import load_document
from src.metrics import question_metrics, summarize
from src.verify import verify_claim

ROOT = Path(__file__).resolve().parent.parent
BENCH_FILE = ROOT / "data" / "benchmark.json"


def load_benchmark() -> dict:
    return json.loads(BENCH_FILE.read_text(encoding="utf-8"))


def is_flagged(r: dict) -> bool:
    """The system 'raises a flag' if it does not fully accept the claim, or rates it HIGH risk."""
    return r["verdict"] != "SUPPORTED" or r["risk"] == "HIGH"


def compute_metrics(results: list[dict]) -> dict:
    n = len(results)
    unsupported = [r for r in results if r["expected"] != "SUPPORTED"]
    supported = [r for r in results if r["expected"] == "SUPPORTED"]
    return {
        "n": n,
        "accuracy": sum(r["verdict"] == r["expected"] for r in results) / n if n else None,
        # share of truly unsupported claims that the system flagged
        "recall": sum(is_flagged(r) for r in unsupported) / len(unsupported) if unsupported else None,
        # share of truly supported claims that the system wrongly flagged
        "false_alarm": sum(is_flagged(r) for r in supported) / len(supported) if supported else None,
        # LLM said SUPPORTED but the deterministic numeric check disagreed
        "guard_catches": sum(r["verdict"] == "SUPPORTED" and bool(r["missing_numbers"]) for r in results),
        # unsupported claims that slipped through unflagged
        "unsafe_passes": sum(not is_flagged(r) for r in unsupported),
        # RAG quality metrics (see src/metrics.py); None when the data is missing
        **summarize(results),
    }


def _verify_with_retry(store, claim: str, k: int, attempts: int = 3) -> dict:
    for attempt in range(1, attempts + 1):
        start = time.perf_counter()
        try:
            result = verify_claim(store, claim, k=k)
        except Exception as e:
            rate_limited = "429" in str(e) or "rate" in str(e).lower()
            if attempt == attempts or not rate_limited:
                raise
            time.sleep(15 * attempt)
        else:
            # time of the successful attempt only (retry waits are not counted)
            result["latency_s"] = time.perf_counter() - start
            return result


def _compact_source(s: dict) -> dict:
    """JSON-safe copy of a retrieved chunk (scores can be numpy floats)."""
    page = s.get("page")
    try:
        page = int(page)
    except (TypeError, ValueError):
        pass
    return {
        "doc_id": s.get("doc_id"),
        "page": page,
        "text": s.get("text", ""),
        "score": float(s.get("score") or 0),
    }


def run_benchmark(progress=None, k: int = 3, pause: float = 1.0) -> list[dict]:
    from src.store import VectorStore  # lazy: heavy import, keeps unit tests light

    spec = load_benchmark()
    path = ROOT / spec["document"]
    store = VectorStore()
    store.add(load_document(path.name, path.read_bytes()))

    results, total = [], len(spec["claims"])
    for i, item in enumerate(spec["claims"], 1):
        r = _verify_with_retry(store, item["claim"], k)
        entry = {
            "id": item["id"],
            "claim": item["claim"],
            "expected": item["expected"],
            "verdict": r["verdict"],
            "risk": r["risk"],
            "missing_numbers": r["missing_numbers"],
            "reason": r["reason"],
            "latency_s": round(r["latency_s"], 3) if r.get("latency_s") is not None else None,
            "sources": [_compact_source(s) for s in r.get("sources", [])],
        }
        entry.update(question_metrics(entry))
        results.append(entry)
        if progress:
            progress(i, total)
        time.sleep(pause)
    return results
