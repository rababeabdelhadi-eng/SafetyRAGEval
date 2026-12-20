"""Evidence-grounded question answering over retrieved chunks."""
import re

from src.evidence import build_evidence, cited_numbers

SYSTEM = """You are an embedded-systems documentation assistant.
Answer ONLY using the numbered sources provided. Cite sources inline like [1] or [2].
Quote numeric values, units and conditions exactly as written (min/typ/max, temperature, etc.).
If the sources do not contain the answer, reply exactly: "Not found in the provided documents."
Do not use outside knowledge. Be concise."""

MIN_SCORE = 0.3  # ignore weak matches

def validate_citations(answer: str, source_count: int) -> str:
    """Reject citations that refer to sources that do not exist."""

    citations = re.findall(r"\[(\d+)\]", answer)

    for citation in citations:
        number = int(citation)

        if number < 1 or number > source_count:
            return "Not found in the provided documents."

    return answer

def clean_answer(text: str) -> str:
    """Normalize model output: plain [n] citations, ASCII hyphens, normal spaces."""
    text = re.sub(r"[【\[]\s*(\d+)\s*[】\]]", r"[\1]", text)
    text = text.replace("\u2011", "-").replace("\u202f", " ").replace("\u00a0", " ")
    return text.strip()



def answer_question(store, question: str, k: int = 5) -> dict:
    hits = [
        h for h in store.query(question, k=k)
        if h["score"] >= MIN_SCORE
    ]

    if not hits:
        return {
            "answer": "Not found in the provided documents.",
            "sources": [],
            "evidence": [],
        }

    # Import the language model only when evidence exists.
    from src.llm import chat

    context = "\n\n".join(
        f"[{i}] ({h['doc_id']}, page {h['page']})\n{h['text']}"
        for i, h in enumerate(hits, 1)
    )

    answer = clean_answer(
    chat(SYSTEM, f"Sources:\n{context}\n\nQuestion: {question}")
    )
    
    answer = validate_citations(answer, len(hits))
    return {
        "answer": answer,
        "sources": hits,
        "evidence": build_evidence(hits, cited_numbers(answer)),
    }
