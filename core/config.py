"""Configuration management for CampusMind AI."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class AppConfig:
    """Application settings loaded from environment variables with safe defaults."""

    project_root: Path = field(default_factory=lambda: PROJECT_ROOT)
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    )
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "qwen3:1.7b"))
    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "nomic-embed-text"))

    chunk_size_tokens: int = field(default_factory=lambda: int(os.getenv("CHUNK_SIZE_TOKENS", "500")))
    chunk_overlap_tokens: int = field(default_factory=lambda: int(os.getenv("CHUNK_OVERLAP_TOKENS", "100")))
    retrieval_top_k: int = field(default_factory=lambda: int(os.getenv("RETRIEVAL_TOP_K", "4")))
    similarity_threshold: float = field(default_factory=lambda: float(os.getenv("SIMILARITY_THRESHOLD", "0.35")))
    llm_timeout_seconds: int = field(default_factory=lambda: int(os.getenv("LLM_TIMEOUT_SECONDS", "120")))
    llm_temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0.1")))

    max_file_size_mb: int = 100
    chroma_collection_name: str = "campusmind_docs"

    @property
    def chroma_persist_dir(self) -> Path:
        raw = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        p = Path(raw)
        return p if p.is_absolute() else self.project_root / p

    @property
    def documents_dir(self) -> Path:
        raw = os.getenv("DOCUMENTS_DIR", "./documents/uploaded")
        p = Path(raw)
        return p if p.is_absolute() else self.project_root / p

    @property
    def registry_path(self) -> Path:
        return self.project_root / "documents" / "registry.json"

    @property
    def embedding_cache_path(self) -> Path:
        return self.project_root / "data" / "embedding_cache.sqlite3"

    @property
    def activity_log_path(self) -> Path:
        return self.project_root / "data" / "activity_log.json"

    def ensure_directories(self) -> None:
        """Create required local storage directories if they do not exist."""
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.documents_dir.mkdir(parents=True, exist_ok=True)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.embedding_cache_path.parent.mkdir(parents=True, exist_ok=True)


def get_config() -> AppConfig:
    """Return an initialized AppConfig with required directories created."""
    cfg = AppConfig()
    cfg.ensure_directories()
    return cfg
