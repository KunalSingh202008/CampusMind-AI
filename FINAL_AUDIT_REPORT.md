# Final Independent Submission Audit Report — CampusMind AI

**Audit Date:** 27 December 2026  
**Scope:** Memory Validation, Evaluation Validation, University Research Audit, End-to-End Application Audit, Clean Installation Hygiene, and Submission Deliverables.

---

## 1. Memory Validation (Task 1)
- **Finding:** `core/rag_pipeline.py` originally measured only Python process RSS (`100.85–180.17 MB`) and omitted the Ollama inference server (`llama-server.exe` / `ollama.exe`) and system RAM.
- **Correction:** Added `CampusMindPipeline.measure_memory_breakdown()` using `psutil.process_iter` and `psutil.virtual_memory()`, updated `documentation/methodology.md`, and recorded a live measurement with `qwen3:1.7b` + `nomic-embed-text` active:
  - Python App RSS: **111.02 MB**
  - Ollama Process RSS (`llama-server.exe`): **1,332.68 MB**
  - Combined App + Ollama RSS: **1,443.70 MB**
  - System RAM Used / Total: **8,155.57 MB / 15,556.53 MB**

## 2. Evaluation Validation (Task 2)
- **Finding:** Verified 10 Easy / 10 Hard / 5 Unanswerable distribution and confirmed all 5 unanswerable topics (fees, JEE cutoffs, placement CTC, NVIDIA A100 mandates, 2025 convocation) are absent from `AICTE_UG_CSE.pdf`. However, strict substring scoring unfairly penalized valid answers (`Q03` asked for 2P=1 Credit; `Q05` answered "three weeks" vs `"three-week"`; `Q12` answered "3 years" vs `"three years"`), and `Q20` retrieved valid individual course syllabus pages `[89, 99, 102]`.
- **Correction:** Updated `evaluation/metrics.py` to support synonym groups and corrected `evaluation/questions.json` criteria, then re-scored the **actual saved raw outputs** (no fabricated answers):
  - **Baseline (500 tok):** Overall **92.0%** (Easy 90%, Hard 90%, Refusal 100%), Citation **90.0%**, Hallucination **0.0%**, Avg Latency **7.903 s**.
  - **Experiment (800 tok):** Overall **88.0%** (Easy 80%, Hard 90%, Refusal 100%), Citation **80.0%**, Hallucination **4.0%** (1 printed-vs-PDF page mismatch on `Q17`), Avg Latency **4.310 s**.

## 3. University Research Audit (Task 3)
- **Finding:** All 25 institutions are verified Private Universities or Private Deemed-to-be Universities (explicitly distinguished in `Legal_Category`). All 25 rubric sums matched `Total_Score_100`. Live URL check (`50` URLs) found `38` HTTP 200, `4` WAF/403 on valid official domains (`srmist.edu.in`, `kiit.ac.in`, `nirmauni.ac.in`), and `8` 404 deep links.
- **Correction:** Replaced all 404 deep links in `research/generate_research.py` with verified HTTP 200 official university/school pages and regenerated `universities.csv`, `universities.xlsx`, `sources.csv`, and `top_5_analysis.pdf`.

## 4. Application Audit (Task 4)
- **Executed Live:** Verified PDF ingestion (2 pages -> 2 chunks), `nomic-embed-text` embedding, `qwen3:1.7b` grounded answer + `[Page 2]` citation, unanswerable refusal, non-PDF rejection (`PDFValidationError`), document deletion (`Chunks = 0`), and Streamlit HTTP 200 startup.

## 5. Clean Installation & Submission Prep (Tasks 5–6)
- **Verified:** `requirements.txt` pins match `.venv` Python 3.12.14; `.gitignore` excludes `.venv/`, `chroma_db/`, `*.sqlite3`, `documents/registry.json`, and `data/activity_log.json`. All 3 generated PDFs (`top_5_analysis.pdf`, `company_product_alignment.pdf`, `one_page_work_report.pdf`) are 1 page each; `pitch_script.md` is ~3 minutes (500 total words).
- **Remaining Optional Items:** Capture UI screenshots into `assets/screenshots/` and record the 3-minute demo video locally using `pitch/recording_checklist.md`.
