# Privacy & Offline Runtime Architecture

## 1. Local Inference vs. Initial Setup
- **Initial Setup (Requires Internet):** Downloading Python dependencies (`uv pip install`) and pulling open-weight Ollama models (`ollama pull qwen3:1.7b`, `ollama pull nomic-embed-text`), plus optional research dataset compilation.
- **Runtime Operation (100% Offline):** Once models are pulled, CampusMind AI requires zero internet connectivity. All PDF parsing, embedding generation, ChromaDB vector search, and Qwen3 1.7B text generation run locally on `http://localhost:11434`.

## 2. Data Sovereignty Guarantees
- **Zero Cloud LLM APIs:** No OpenAI, Anthropic, Google Gemini, or third-party inference keys are used or accepted.
- **Local Storage:** Uploaded PDFs (`documents/uploaded/`), document metadata (`documents/registry.json`), embedding cache (`data/embedding_cache.sqlite3`), and vector indices (`chroma_db/`) remain strictly on local disk.
- **Clean Deletion:** Deleting a document from the Document Library removes its vectors from ChromaDB and its entry from `registry.json`.
