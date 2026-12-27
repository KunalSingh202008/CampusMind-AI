# CampusMind AI
### Private On-Device University Knowledge Intelligence Assistant

> **"Your University Knowledge. Your Device. Your Control."**

---

## 1. Project Overview
CampusMind AI is a 100% local, privacy-first Retrieval-Augmented Generation (RAG) assistant built for universities, students, faculty, and academic administrators. It ingests large institutional PDFs (40–200+ pages), indexes them locally, and answers natural-language questions with **verified original PDF page citations** and **honest refusals** when information is absent.

## 2. Problem Statement
Universities rely on 100–300 page curriculum handbooks, examination regulations, and accreditation documents. Manual search is slow, while uploading internal academic documents to cloud LLMs introduces data-privacy, compliance, and recurring token-cost concerns.

## 3. Solution
CampusMind AI runs a compact open-weight language model (**Qwen3 1.7B**, `< 4B` parameters) and local embeddings (**Nomic Embed Text**) via **Ollama**, paired with a persistent **ChromaDB** vector store and a 5-page **Streamlit** SaaS interface—all on consumer hardware with zero cloud API dependencies.

## 4. Key Features
- **Page-Preserving PDF Ingestion:** Validates PDFs, detects duplicates (SHA-256) and empty pages, and preserves exact 1-based PDF page numbers on every chunk.
- **Configurable Sentence-Aware Chunking:** Supports Baseline (500 tokens) and Experiment (800 tokens) configurations with overlap.
- **100% Local Embeddings & Vector Store:** Batch-embeds with `nomic-embed-text` (SQLite-cached) and stores vectors in local ChromaDB without duplicate chunks.
- **Threshold-Gated Retrieval & Refusal:** Filters out low-relevance chunks and explicitly refuses unanswerable queries.
- **Programmatic Citation Verification:** Verifies that every `[Page X]` citation matches retrieved chunk metadata and original page text.
- **5-Page Interactive Dashboard:** Main Dashboard, Document Library, AI Knowledge Assistant, Evaluation Lab (Plotly), and System & Privacy.
- **Reproducible Evaluation & Market Research:** 25-question benchmark + 25-university Indian private university dataset + REDUCATE.AI/PLANTO.AI product alignment.

## 5. Architecture
```
PDF Document -> PyMuPDF (Page-Preserving Extraction) -> Sentence-Aware Chunking
  -> Ollama nomic-embed-text (Local Embeddings + SQLite Cache) -> ChromaDB (Local Vector Store)
  -> User Question -> Semantic Retrieval + Similarity Threshold -> Qwen3 1.7B (Strict Grounded Prompt)
  -> Programmatic Citation Verification -> Grounded Response + Page Citations + Source Passages
```
See [documentation/architecture.md](documentation/architecture.md) for module-level details.

## 6. Technology Stack
- **Backend & AI:** Python 3.12, Ollama (`qwen3:1.7b`, `nomic-embed-text`), PyMuPDF, ChromaDB, NumPy, Pandas, psutil
- **Frontend:** Streamlit, Plotly, Custom CSS
- **Evaluation & Exports:** Pandas, NumPy, OpenPyXL, ReportLab, Python `statistics`, `pytest`

## 7. Hardware Requirements
- **Tested Hardware:** Windows 11, AMD Ryzen 7 7735HS, 16 GB RAM, NVIDIA RTX 3050 6 GB VRAM
- **Minimum Recommended:** 8–16 GB RAM, ~2 GB disk space for local models (`qwen3:1.7b` + `nomic-embed-text`)

## 8. Installation Instructions (< 10 Minutes)
```powershell
# 1. Clone the repository
git clone <your-repo-url>
cd CampusMind-AI

# 2. Create a Python 3.12 virtual environment (recommended for prebuilt Windows wheels)
uv venv --python 3.12 .venv
.venv\Scripts\activate

# 3. Install pinned dependencies
uv pip install -r requirements.txt

# 4. Copy environment template
copy .env.example .env
```

## 9. Ollama Setup
Install Ollama from https://ollama.com/download and ensure the Ollama local server is running (`http://localhost:11434`).

## 10. Model Download Commands
```powershell
ollama pull qwen3:1.7b
ollama pull nomic-embed-text
ollama list
```
- **Generation Model:** `qwen3:1.7b` (~1.4 GB, `< 4B` parameters — satisfies the `<4B` requirement)
- **Embedding Model:** `nomic-embed-text` (~274 MB)

## 11. PDF Document Setup
The verified 218-page official sample document is located at `documents/sample/AICTE_UG_CSE.pdf` (source manifest in `documents/source_manifest.json`):
- **Title:** *AICTE Model Curriculum for UG Degree Course in Computer Science and Engineering (2022)*
- **URL:** https://www.aicte.gov.in/sites/default/files/Model_Curriculum/AICTE%20-%20UG%20CSE.pdf

## 12. Application Launch Commands
```powershell
.venv\Scripts\activate
streamlit run app.py
```
Then open `http://localhost:8501` in your browser.

## 13. Evaluation Instructions
```powershell
.venv\Scripts\activate
python -m evaluation.compare
```
This runs all 25 questions in `evaluation/questions.json` under both Baseline (`chunk_size=500`) and Experiment (`chunk_size=800`) and writes raw outputs to `evaluation/results/`.

## 14. Metrics Methodology
See [documentation/methodology.md](documentation/methodology.md) for exact definitions of Overall/Easy/Hard/Refusal Accuracy, Citation Accuracy, Hallucination Rate, Latency, and RAM.

## 15. Before-and-After Experiment & 16. Actual Evaluation Results
Measured on the 25-question benchmark ([evaluation/questions.json](evaluation/questions.json)) over the 218-page `AICTE_UG_CSE.pdf` using `qwen3:1.7b` and `nomic-embed-text`:

| Metric | Baseline (500 tok) | Experiment (800 tok) |
| :--- | :---: | :---: |
| **Overall Accuracy** | **92.0%** (23/25) | 88.0% (22/25) |
| **Easy / Hard / Refusal** | 90% / 90% / 100% | 80% / 90% / 100% |
| **Citation Accuracy** | **90.0%** | 80.0% |
| **Hallucination Rate** | **0.0%** | 4.0% |
| **Avg Response Time** | 7.903 s | 4.310 s |
| **Peak Python RSS** | 180.17 MB | 114.45 MB |

Live host memory breakdown with `qwen3:1.7b` + `nomic-embed-text` active: **111.02 MB** (Python App RSS) + **1,332.68 MB** (Ollama `llama-server.exe` RSS) = **1,443.70 MB** combined (8.16 GB / 15.19 GB system RAM used). Full raw outputs are in `evaluation/results/` and `evaluation/results/failure_analysis.md`.

## 17. Limitations
- Compact 1.7B models can occasionally miss multi-row table cells when dense PDF tables span pages.
- Initial model pulling and Python dependency installation require internet access; runtime inference is 100% offline.
- Scanned image-only PDFs without embedded text require OCR (not enabled in the baseline pipeline).

## 18. Privacy Explanation
See [documentation/privacy.md](documentation/privacy.md). All PDFs, embeddings, vector indices, and LLM inference stay on local disk and `localhost:11434`.

## 19. Future Roadmap
- Hybrid BM25 + dense vector retrieval for exact course-code lookups.
- Role-based access control (RBAC) for student vs. faculty vs. admin collections.
- Integration with REDUCATE.AI LMS and PLANTO.AI PlantoOS agent workflows.

## 20. Screenshots
Screenshots of the 5-page Streamlit application can be saved under `assets/screenshots/`.

## 21. License & Acknowledgements
Built for the **REDUCATE.AI | PLANTO.AI AI & Data Science Internship Assignment**. Uses open-source models (Qwen3 1.7B, Nomic Embed Text) via Ollama, ChromaDB, PyMuPDF, and Streamlit.
