"""Local embedding generation via Ollama with SQLite caching and batch support."""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
from pathlib import Path

import requests

logger = logging.getLogger(__name__)


class EmbeddingError(RuntimeError):
    """Raised when local embedding generation fails."""


class LocalEmbeddingClient:
    """Generates embeddings locally using Ollama's /api/embed endpoint."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "nomic-embed-text",
        cache_path: Path | None = None,
        timeout_seconds: int = 180,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.cache_path = Path(cache_path) if cache_path else None
        self.timeout_seconds = timeout_seconds
        if self.cache_path:
            self._init_cache()

    def _init_cache(self) -> None:
        assert self.cache_path is not None
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.cache_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS embedding_cache (
                    cache_key TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    vector_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _make_key(self, text: str) -> str:
        digest = hashlib.sha256(f"{self.model}::{text}".encode("utf-8")).hexdigest()
        return digest

    def _get_cached(self, keys: list[str]) -> dict[str, list[float]]:
        if not self.cache_path or not keys:
            return {}
        found: dict[str, list[float]] = {}
        with sqlite3.connect(self.cache_path) as conn:
            placeholders = ",".join("?" for _ in keys)
            rows = conn.execute(
                f"SELECT cache_key, vector_json FROM embedding_cache WHERE cache_key IN ({placeholders})",
                keys,
            ).fetchall()
            for key, vec_json in rows:
                found[key] = json.loads(vec_json)
        return found

    def _put_cached(self, items: list[tuple[str, list[float]]]) -> None:
        if not self.cache_path or not items:
            return
        with sqlite3.connect(self.cache_path) as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO embedding_cache (cache_key, model, vector_json) VALUES (?, ?, ?)",
                [(k, self.model, json.dumps(vec)) for k, vec in items],
            )
            conn.commit()

    def is_model_available(self) -> tuple[bool, str]:
        """Verify that Ollama is reachable and the embedding model is pulled."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            resp.raise_for_status()
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            available = any(
                m == self.model or m.startswith(f"{self.model}:") for m in models
            )
            if available:
                return True, f"Embedding model '{self.model}' is ready."
            return False, (
                f"Embedding model '{self.model}' not found in Ollama. "
                f"Run: ollama pull {self.model}"
            )
        except requests.RequestException as exc:
            return False, f"Cannot connect to Ollama at {self.base_url}: {exc}"

    def embed_texts(self, texts: list[str], batch_size: int = 8) -> list[list[float]]:
        """Generate embeddings for a list of texts using cache + batched Ollama calls."""
        if not texts:
            return []

        keys = [self._make_key(t) for t in texts]
        cached = self._get_cached(keys)
        results: list[list[float] | None] = [cached.get(k) for k in keys]

        missing_indices = [i for i, vec in enumerate(results) if vec is None]
        if not missing_indices:
            return [vec for vec in results if vec is not None]

        to_cache: list[tuple[str, list[float]]] = []
        for start in range(0, len(missing_indices), batch_size):
            batch_idx = missing_indices[start : start + batch_size]
            batch_texts = [texts[i] for i in batch_idx]
            try:
                resp = requests.post(
                    f"{self.base_url}/api/embed",
                    json={"model": self.model, "input": batch_texts},
                    timeout=self.timeout_seconds,
                )
                resp.raise_for_status()
                payload = resp.json()
                embeddings = payload.get("embeddings")
                if not embeddings or len(embeddings) != len(batch_texts):
                    raise EmbeddingError(
                        f"Unexpected embedding response shape from Ollama for model '{self.model}'."
                    )
                batch_cache: list[tuple[str, list[float]]] = []
                for idx, vec in zip(batch_idx, embeddings):
                    results[idx] = vec
                    batch_cache.append((keys[idx], vec))
                self._put_cached(batch_cache)
            except requests.RequestException as exc:
                raise EmbeddingError(
                    f"Ollama embedding request failed for '{self.model}': {exc}"
                ) from exc

        return [vec for vec in results if vec is not None]

    def embed_query(self, query: str) -> list[float]:
        """Embed a single query string."""
        vectors = self.embed_texts([query], batch_size=1)
        if not vectors:
            raise EmbeddingError("Failed to generate query embedding.")
        return vectors[0]
