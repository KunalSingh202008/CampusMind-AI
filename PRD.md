# Product Requirements Document (PRD): CampusMind AI

## 1. Overview
**Product Name:** CampusMind AI — Private On-Device University Knowledge Intelligence Assistant  
**Tagline:** *"Your University Knowledge. Your Device. Your Control."*  
**Target Users:** University students, faculty members, academic advisors, and institutional administrators.  

## 2. Core Problem
Universities maintain hundreds of academic handbooks, AICTE/UGC curriculum PDFs, examination regulations, and policy documents. Searching across 40+ page PDFs manually is slow, while uploading internal institutional documents to cloud LLMs creates data-privacy, IP, and compliance risks.

## 3. Functional Requirements
1. **100% Local Inference & Retrieval:**
   - Generation LLM: `qwen3:1.7b` (< 4B parameters) via local Ollama (`http://localhost:11434`).
   - Embedding Model: `nomic-embed-text` via local Ollama.
   - Vector Store: Local persistent ChromaDB.
   - Zero paid API keys, zero cloud LLM calls.
2. **PDF Document Management:**
   - Upload, validate (extension, magic header, size, readable pages), detect duplicates (SHA-256 hash), detect empty pages, store metadata, delete, and re-index.
   - Preserve original 1-based PDF page numbers on every extracted page and chunk.
   - Grounded sample document: Publicly accessible official university/AICTE curriculum PDF (>= 40 pages) with verified URL and manifest.
3. **Configurable Chunking & Semantic Retrieval:**
   - Baseline: 500 tokens (~2000 chars / token-aware word/sentence boundaries), 100-token overlap, top-k = 4.
   - Configurable similarity threshold so low-relevance passages trigger honest refusal.
4. **Citation Verification & Grounded Generation:**
   - Strict system prompt forbidding fabrication.
   - Programmatic citation verification confirming cited page numbers exist in retrieved chunks and that passages match the indexed page text.
   - Expandable source evidence panel below every answer.
5. **5-Page Interactive Streamlit UI:**
   - Main Dashboard, Document Library, AI Knowledge Assistant, Evaluation Lab, System & Privacy.
6. **Reproducible AI Evaluation Framework (Part B):**
   - 25 manually authored questions (10 Easy, 10 Hard, 5 Unanswerable) from the actual PDF.
   - Baseline (chunk_size=500) vs Experiment (chunk_size=800) with identical overlap=100, top_k=4, LLM, embeddings, and prompt.
   - Metrics: Accuracy, Easy/Hard/Refusal accuracy, Citation accuracy, Hallucination rate, Mean/Median response time, Mean/Peak RAM (psutil).
   - 3 Worst Failures analysis report.
7. **Market Research & Product Alignment (Part C):**
   - 25 verified Indian private universities scored on a transparent 100-point rubric (`universities.csv`, `universities.xlsx`, `sources.csv`, `top_5_analysis.pdf`).
   - Product-market fit report for REDUCATE.AI and PLANTO.AI (`company_product_alignment.pdf`).
8. **Business Pitch & Reporting (Part D):**
   - 3-minute pitch script, storyboard, recording checklist, GitHub README, and one-page work report (`one_page_work_report.pdf`).
