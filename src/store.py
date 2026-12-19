"""Vector store: Sentence Transformers embeddings + in-memory ChromaDB."""
from functools import lru_cache
from uuid import uuid4

import chromadb
from sentence_transformers import SentenceTransformer

from src.ingest import Chunk

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


def embed(texts: list[str]) -> list[list[float]]:
    return get_model().encode(texts, normalize_embeddings=True).tolist()


class VectorStore:
    """One store per user session (unique collection name avoids cross-user mixing)."""

    def __init__(self):
        self.client = chromadb.EphemeralClient()
        self.col = self.client.get_or_create_collection(
            f"specs_{uuid4().hex[:8]}", metadata={"hnsw:space": "cosine"}
        )

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        self.col.upsert(
            ids=[c.chunk_id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=embed([c.text for c in chunks]),
            metadatas=[{"doc_id": c.doc_id, "page": c.page} for c in chunks],
        )

    def query(self, question: str, k: int = 5, doc_id: str | None = None) -> list[dict]:
        n = self.col.count()
        if n == 0:
            return []
        res = self.col.query(
            query_embeddings=embed([question]),
            n_results=min(k, n),
            where={"doc_id": doc_id} if doc_id else None,
        )
        hits = []
        for i, chunk_id in enumerate(res["ids"][0]):
            meta = res["metadatas"][0][i]
            hits.append({
                "chunk_id": chunk_id,
                "text": res["documents"][0][i],
                "doc_id": meta["doc_id"],
                "page": meta["page"],
                "score": round(1 - res["distances"][0][i], 3),
            })
        return hits
