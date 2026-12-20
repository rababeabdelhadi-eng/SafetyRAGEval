"""Simple, deterministic RAG evaluation metrics.

Standard library only (no streamlit, chromadb, torch, groq or pandas), so it
runs in CI and can be unit-tested with tiny hand-made examples.
"""
import re

K_VALUES = (1, 3)

_NUMBER = re.compile(r"(?<![A-Za-z\d.])[-+]?\d+(?:\.\d+)?")
_TERM = re.compile(r"[a-z]{4,}")

# Generic words that appear in explanations but say nothing about the evidence.
STOPWORDS = frozenset({
    "that", "this", "with", "from", "have", "been", "were", "which", "there",
    "their", "also", "only", "than", "into", "does", "document", "documents",
    "source", "sources", "state", "states", "stated", "statement", "claim",
    "claims", "datasheet", "evidence", "text", "explicitly", "passage",
    "passages", "provided", "provide", "provides", "match", "matches",
    "mention", "mentions", "show", "shows", "specified", "specifies", "says",
    "described", "indicates", "indicate", "retrieved",
})


def _normalize(text) -> str:
    """Unify dash characters and drop thousand separators so numbers compare cleanly."""
    text = str(text or "")
    for ch in "\u2013\u2212\u2014\u2011":
        text = text.replace(ch, "-")
    return re.sub(r"(?<=\d),(?=\d{3})", "", text)


def numbers_in(text) -> set:
    """Absolute numeric values found in the text (sign ignored)."""
    return {abs(float(m)) for m in _NUMBER.findall(_normalize(text))}


def key_terms(text) -> set:
    """Lower-case words of 4+ letters, without generic stopwords."""
    return {w for w in _TERM.findall(_normalize(text).lower()) if w not in STOPWORDS}


def ranked_sources(sources) -> list:
    """Retrieved chunks, best score first (ties keep their original order)."""
    return sorted(sources or [], key=lambda s: -(s.get("score") or 0))


def first_relevant_rank(claim, sources):
    """Rank (1 = best) of the first chunk that contains every number in the claim.

    Returns 0 if no chunk does, and None if the claim has no numbers
    (the metric cannot be measured for it).
    """
    needed = numbers_in(claim)
    if not needed:
        return None
    for rank, src in enumerate(ranked_sources(sources), 1):
        if needed <= numbers_in(src.get("text", "")):
            return rank
    return 0


def reciprocal_rank(rank) -> float:
    """1/rank for a hit, 0.0 for a miss."""
    return 1.0 / rank if rank else 0.0


def groundedness(reason, sources):
    """Share of the numbers and key terms in `reason` that appear in the evidence.

    Returns None when there is no evidence or nothing to check.
    """
    evidence = " ".join(s.get("text", "") for s in sources or [])
    if not evidence.strip():
        return None
    nums, terms = numbers_in(reason), key_terms(reason)
    total = len(nums) + len(terms)
    if total == 0:
        return None
    found = len(nums & numbers_in(evidence)) + len(terms & key_terms(evidence))
    return found / total


def question_metrics(result: dict) -> dict:
    """Per-question metrics from one benchmark result (uses .get, so old results work)."""
    sources = result.get("sources") or []
    rank = None
    if result.get("expected") == "SUPPORTED":  # evidence should exist only for these
        rank = first_relevant_rank(result.get("claim", ""), sources)
    return {
        "first_relevant_rank": rank,
        "groundedness": groundedness(result.get("reason", ""), sources),
    }


def _mean(values):
    return sum(values) / len(values) if values else None


def summarize(results: list) -> dict:
    """Aggregate metrics over per-question results. Missing data gives None."""
    ranks = [r["first_relevant_rank"] for r in results if r.get("first_relevant_rank") is not None]
    out = {}
    for k in K_VALUES:
        out[f"hit_rate_at_{k}"] = (
            sum(1 <= x <= k for x in ranks) / len(ranks) if ranks else None
        )
    out["mrr"] = _mean([reciprocal_rank(x) for x in ranks])
    out["groundedness"] = _mean(
        [r["groundedness"] for r in results if r.get("groundedness") is not None]
    )
    abstain = [r for r in results if r.get("expected") == "NOT_ENOUGH_EVIDENCE"]
    out["abstention_accuracy"] = (
        sum(r.get("verdict") == "NOT_ENOUGH_EVIDENCE" for r in abstain) / len(abstain)
        if abstain else None
    )
    latencies = [r["latency_s"] for r in results if r.get("latency_s") is not None]
    out["latency_avg"] = _mean(latencies)
    out["latency_max"] = max(latencies) if latencies else None
    return out
