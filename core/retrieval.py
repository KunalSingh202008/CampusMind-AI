"""Semantic retrieval with relevance threshold filtering."""

from __future__ import annotations

from dataclasses import dataclass

from core.embeddings import LocalEmbeddingClient
from core.vector_store import RetrievedChunk, VectorStore


@dataclass
class RetrievalOutput:
    """Result of semantic retrieval and relevance filtering."""

    query: str
    all_candidates: list[RetrievedChunk]
    relevant_chunks: list[RetrievedChunk]
    max_similarity: float
    has_sufficient_evidence: bool


class SemanticRetriever:
    """Retrieves top-k passages and filters out low-relevance chunks."""

    def __init__(
        self,
        embedder: LocalEmbeddingClient,
        vector_store: VectorStore,
        top_k: int = 4,
        similarity_threshold: float = 0.35,
    ) -> None:
        self.embedder = embedder
        self.vector_store = vector_store
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

    def retrieve(
        self,
        query: str,
        doc_id: str | None = None,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
    ) -> RetrievalOutput:
        """Embed query, fetch top-k candidates, and filter by similarity threshold."""
        cleaned_query = query.strip()
        if not cleaned_query:
            return RetrievalOutput(
                query=query,
                all_candidates=[],
                relevant_chunks=[],
                max_similarity=0.0,
                has_sufficient_evidence=False,
            )

        k = top_k if top_k is not None else self.top_k
        thresh = similarity_threshold if similarity_threshold is not None else self.similarity_threshold

        q_vec = self.embedder.embed_query(cleaned_query)
        candidates = self.vector_store.query(query_embedding=q_vec, top_k=k, doc_id=doc_id)
        if not candidates:
            return RetrievalOutput(
                query=cleaned_query,
                all_candidates=[],
                relevant_chunks=[],
                max_similarity=0.0,
                has_sufficient_evidence=False,
            )

        max_sim = max(c.similarity for c in candidates)
        relevant = [c for c in candidates if c.similarity >= thresh]

        return RetrievalOutput(
            query=cleaned_query,
            all_candidates=candidates,
            relevant_chunks=relevant,
            max_similarity=max_sim,
            has_sufficient_evidence=len(relevant) > 0,
        )
