
"""Vector store: Sentence Transformers embeddings + ChromaDB."""

from functools import lru_cache
from uuid import uuid4

import chromadb
from sentence_transformers import SentenceTransformer

from src.ingest import Chunk

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    """Load the embedding model once and reuse it."""
    return SentenceTransformer(MODEL_NAME)


def embed(texts: list[str]) -> list[list[float]]:
    """Convert text into normalized embedding vectors."""

    if not texts:
        return []

    return get_model().encode(
        texts,
        normalize_embeddings=True
    ).tolist()


class VectorStore:
    """
    One isolated ChromaDB collection per user session.

    Re-indexing a document replaces its previous chunks
    to prevent stale evidence from remaining searchable.
    """

    def __init__(self):

        self.client = chromadb.EphemeralClient()

        self.col = self.client.get_or_create_collection(
            f"specs_{uuid4().hex}",
            metadata={"hnsw:space": "cosine"}
        )

    def add(self, chunks: list[Chunk]) -> None:
        """Add or replace document chunks."""

        if not chunks:
            return

        # Generate embeddings before modifying the database.
        embeddings = embed([chunk.text for chunk in chunks])

        # Identify documents being updated.
        doc_ids = {chunk.doc_id for chunk in chunks}

        # Remove previous chunks belonging to these documents.
        for doc_id in doc_ids:
            self.col.delete(
                where={"doc_id": doc_id}
            )

        # Insert the latest document chunks.
        self.col.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            embeddings=embeddings,
            metadatas=[
                {
                    "doc_id": chunk.doc_id,
                    "page": chunk.page
                }
                for chunk in chunks
            ]
        )

    def query(
        self,
        question: str,
        k: int = 5,
        doc_id: str | None = None
    ) -> list[dict]:
        """Retrieve the most relevant document passages."""

        if not question or not question.strip():
            return []

        if k <= 0:
            return []

        where = {"doc_id": doc_id} if doc_id else None

        # Count only matching documents when filtering.
        count = (
            self.col.count(where=where)
            if where else self.col.count()
        )

        if count == 0:
            return []

        query_embedding = embed([question])

        results = self.col.query(
            query_embeddings=query_embedding,
            n_results=min(k, count),
            where=where
        )

        hits = []

        ids = results["ids"][0]
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for chunk_id, text, metadata, distance in zip(
            ids,
            documents,
            metadatas,
            distances
        ):

            hits.append({
                "chunk_id": chunk_id,
                "text": text,
                "doc_id": metadata["doc_id"],
                "page": metadata["page"],
                "score": round(1 - distance, 3)
            })

        return hits
