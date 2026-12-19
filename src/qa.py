"""Evidence-grounded question answering over retrieved chunks."""
from src.llm import chat

SYSTEM = """You are an embedded-systems documentation assistant.
Answer ONLY using the numbered sources provided. Cite sources inline like [1] or [2].
Quote numeric values, units and conditions exactly as written (min/typ/max, temperature, etc.).
If the sources do not contain the answer, reply exactly: "Not found in the provided documents."
Do not use outside knowledge. Be concise."""

MIN_SCORE = 0.25  # ignore weak matches


def answer_question(store, question: str, k: int = 5) -> dict:
    hits = [h for h in store.query(question, k=k) if h["score"] >= MIN_SCORE]
    if not hits:
        return {"answer": "Not found in the provided documents.", "sources": []}

    context = "\n\n".join(
        f"[{i}] ({h['doc_id']}, page {h['page']})\n{h['text']}"
        for i, h in enumerate(hits, 1)
    )
    answer = chat(SYSTEM, f"Sources:\n{context}\n\nQuestion: {question}")
    return {"answer": answer, "sources": hits}
