"""Persistent ChromaDB vector store with deduplication and document lifecycle management."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings

from core.chunking import TextChunk

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """A single chunk returned from semantic retrieval."""

    chunk_id: str
    doc_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str
    distance: float
    similarity: float


class VectorStore:
    """Manages persistent ChromaDB storage for CampusMind AI."""

    def __init__(self, persist_dir: Path, collection_name: str = "campusmind_docs") -> None:
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self._client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count_chunks(self, doc_id: str | None = None) -> int:
        """Return total chunks in store or for a specific document."""
        if doc_id is None:
            return self._collection.count()
        res = self._collection.get(where={"doc_id": doc_id}, include=[])
        return len(res.get("ids", []))

    def list_indexed_doc_ids(self) -> set[str]:
        """Return distinct doc_ids currently stored in the collection."""
        res = self._collection.get(include=["metadatas"])
        metadatas = res.get("metadatas") or []
        return {str(m["doc_id"]) for m in metadatas if m and "doc_id" in m}

    def delete_document(self, doc_id: str) -> int:
        """Remove all chunks belonging to doc_id. Returns number of deleted chunks."""
        existing = self._collection.get(where={"doc_id": doc_id}, include=[])
        ids = existing.get("ids", [])
        if ids:
            self._collection.delete(where={"doc_id": doc_id})
            logger.info("Deleted %d chunks for doc_id=%s", len(ids), doc_id)
        return len(ids)

    def upsert_chunks(
        self,
        chunks: list[TextChunk],
        embeddings: list[list[float]],
        replace_existing: bool = True,
    ) -> int:
        """Insert or update chunks for a document while preventing duplicate chunk IDs."""
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have identical lengths.")
        if not chunks:
            return 0

        doc_ids = {c.doc_id for c in chunks}
        if replace_existing:
            for d_id in doc_ids:
                self.delete_document(d_id)

        # Deduplicate by chunk_id defensively
        seen_ids: set[str] = set()
        ids: list[str] = []
        docs: list[str] = []
        vecs: list[list[float]] = []
        metas: list[dict[str, Any]] = []

        for chunk, emb in zip(chunks, embeddings):
            if chunk.chunk_id in seen_ids:
                continue
            seen_ids.add(chunk.chunk_id)
            ids.append(chunk.chunk_id)
            docs.append(chunk.text)
            vecs.append(emb)
            metas.append(
                {
                    "doc_id": chunk.doc_id,
                    "filename": chunk.filename,
                    "page_number": int(chunk.page_number),
                    "chunk_index": int(chunk.chunk_index),
                    "token_estimate": int(chunk.token_estimate),
                }
            )

        batch_size = 100
        for start in range(0, len(ids), batch_size):
            end = start + batch_size
            self._collection.upsert(
                ids=ids[start:end],
                documents=docs[start:end],
                embeddings=vecs[start:end],
                metadatas=metas[start:end],
            )
        return len(ids)

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 4,
        doc_id: str | None = None,
    ) -> list[RetrievedChunk]:
        """Run cosine similarity search in ChromaDB and return sorted RetrievedChunks."""
        total = self.count_chunks(doc_id=doc_id)
        if total == 0:
            return []

        n_results = min(top_k, total)
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if doc_id:
            kwargs["where"] = {"doc_id": doc_id}

        raw = self._collection.query(**kwargs)
        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        dists = (raw.get("distances") or [[]])[0]

        results: list[RetrievedChunk] = []
        for cid, text, meta, dist in zip(ids, docs, metas, dists):
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            results.append(
                RetrievedChunk(
                    chunk_id=str(cid),
                    doc_id=str(meta.get("doc_id", "")),
                    filename=str(meta.get("filename", "")),
                    page_number=int(meta.get("page_number", 0)),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    text=str(text),
                    distance=float(dist),
                    similarity=similarity,
                )
            )
        results.sort(key=lambda r: r.similarity, reverse=True)
        return results

    def reset_collection(self) -> None:
        """Delete and recreate the vector collection (useful for clean experiments)."""
        self._client.delete_collection(self.collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
