# System Architecture: CampusMind AI

## 1. High-Level Pipeline
```
PDF Document
  -> [core/pdf_processor.py] PyMuPDF page-by-page extraction + SHA-256 + empty-page check + text cleaning
  -> [core/chunking.py] Sentence/heading-aware configurable token chunker (preserving page_number)
  -> [core/embeddings.py] Local Ollama nomic-embed-text batch embeddings + disk/memory cache
  -> [core/vector_store.py] Local persistent ChromaDB (deduplicated chunk IDs, metadata filtering)
  -> [core/retrieval.py] Query embedding -> ChromaDB cosine similarity -> threshold filtering
  -> [core/llm.py] Local Ollama qwen3:1.7b with strict grounded system prompt
  -> [core/citations.py] Programmatic citation verification against retrieved chunks & page text
  -> [core/rag_pipeline.py] Orchestrator + multi-turn history guard + latency/RAM instrumentation
```

## 2. Module Responsibilities
- `core/config.py`: Typed dataclass/settings loaded from `.env` and defaults, path management.
- `core/pdf_processor.py`: Validates PDFs, extracts text per 1-indexed page, cleans whitespace/control chars without altering page numbers, computes SHA-256, saves `documents/registry.json`.
- `core/chunking.py`: Splits page text into ~`chunk_size` token chunks with `overlap` tokens, respecting paragraph/heading/sentence boundaries.
- `core/embeddings.py`: Calls `POST /api/embed` on local Ollama, supports batching, retries, and SQLite/JSON embedding cache.
- `core/vector_store.py`: Manages ChromaDB `PersistentClient`, collection `campusmind_docs`, prevents duplicate chunk IDs, supports document deletion and re-indexing.
- `core/retrieval.py`: Embeds query, queries ChromaDB, converts cosine distance to similarity `1 - distance`, filters by `similarity_threshold`, returns `RetrievalResult`.
- `core/llm.py`: Checks Ollama health/models, calls `POST /api/chat` with `qwen3:1.7b` (disabling thinking tags or stripping `<think>...</think>` cleanly for user output while preserving groundedness), tracks inference time.
- `core/citations.py`: Verifies that every cited page number is in retrieved metadata and checks substring/token overlap between retrieved passage and original page text.
- `core/rag_pipeline.py`: End-to-end `ingest_document()` and `answer_question()` with refusal logic when `len(relevant_chunks) == 0`.
- `ui/`: Modular Streamlit pages (`dashboard.py`, `documents.py`, `assistant.py`, `evaluation.py`, `system_privacy.py`, `styles.py`) orchestrated by `app.py`.
- `evaluation/`: `questions.json`, `metrics.py`, `evaluate.py`, `compare.py`, `failure_analysis.py`.
