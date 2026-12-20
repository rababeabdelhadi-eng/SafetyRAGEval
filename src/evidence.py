"""Helpers that turn retrieved passages into traceable evidence items.

Pure Python on purpose: no heavy imports, so it can be tested in CI.
"""
import re

CITATION = re.compile(r"\[(\d+)\]")


def format_citation(doc_id, page) -> str:
    """Short human-readable source label, e.g. 'esp32.pdf, p.12'."""
    doc = str(doc_id) if doc_id not in (None, "") else "unknown document"
    if page in (None, ""):
        return doc
    return f"{doc}, p.{page}"


def cited_numbers(answer: str) -> set[int]:
    """Source numbers that appear as [n] in an answer."""
    return {int(n) for n in CITATION.findall(answer or "")}


def build_evidence(hits: list[dict] | None, cited=()) -> list[dict]:
    """Turn retrieved hits into evidence items.

    `cited` holds the 1-based source numbers that the answer or the verifier
    actually used. Missing hit keys are tolerated (they become None).
    """
    cited = set(cited)
    items = []
    for i, hit in enumerate(hits or [], 1):
        doc_id = hit.get("doc_id")
        page = hit.get("page")
        items.append({
            "index": i,
            "doc_id": doc_id,
            "doc_name": doc_id,
            "page": page,
            "chunk_id": hit.get("chunk_id"),
            "text": hit.get("text", ""),
            "score": hit.get("score"),
            "cited": i in cited,
            "citation": format_citation(doc_id, page),
        })
    return items
