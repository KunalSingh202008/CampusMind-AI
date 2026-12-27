# CampusMind AI — Technical Architecture

## 1. System Overview
CampusMind AI is a modular, 100% local Retrieval-Augmented Generation (RAG) system built for academic institutions. All PDF parsing, chunking, embedding generation, vector storage, semantic retrieval, LLM inference, and citation verification run on-device.

## 2. Data & Control Flow
1. **Ingestion (`core/pdf_processor.py`):** Validates `.pdf` extension, magic header, size, and encryption; extracts text page-by-page using PyMuPDF (`pymupdf`) with strict 1-based `page_number` preservation; detects empty pages and SHA-256 duplicates.
2. **Chunking (`core/chunking.py`):** Splits each page's cleaned text along paragraph/heading/sentence boundaries into configurable token chunks (Baseline: 500 tokens, 100 overlap; Experiment: 800 tokens, 100 overlap) without crossing page boundaries, guaranteeing exact page attribution.
3. **Embeddings (`core/embeddings.py`):** Calls local Ollama `/api/embed` using `nomic-embed-text` in batches of 32, backed by a local SQLite cache (`data/embedding_cache.sqlite3`) to avoid redundant re-embedding.
4. **Vector Store (`core/vector_store.py`):** Persists vectors and metadata (`doc_id`, `filename`, `page_number`, `chunk_index`) in local ChromaDB (`chroma_db/`). Prevents duplicate chunk IDs and supports clean document deletion and re-indexing.
5. **Retrieval (`core/retrieval.py`):** Embeds user queries locally, performs cosine similarity search (`top_k=4`), and filters candidates below `similarity_threshold` (default `0.35`). Insufficient evidence triggers an explicit refusal before LLM generation.
6. **Generation (`core/llm.py`):** Invokes local Ollama `/api/chat` with `qwen3:1.7b` (<4B parameters) under a strict 10-rule grounded system prompt and low temperature (`0.1`).
7. **Citation Verification (`core/citations.py`):** Parses `[Page X]` references from the model's answer, verifies every claimed page exists in the retrieved chunk metadata, and checks that each retrieved passage is present in the original extracted page text.
