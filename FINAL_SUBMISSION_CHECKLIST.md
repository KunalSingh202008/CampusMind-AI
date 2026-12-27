# Final Submission Checklist — CampusMind AI

## Core AI & Local Runtime
- [x] Qualifying local LLM `< 4B` parameters (`qwen3:1.7b`, 1.7B) via local Ollama
- [x] Local embedding model (`nomic-embed-text`) via local Ollama
- [x] Zero paid APIs or cloud LLM calls
- [x] Official >= 40-page public PDF (`documents/sample/AICTE_UG_CSE.pdf`, 218 pages) with verified URL in `documents/source_manifest.json`
- [x] Page numbers preserved across extraction, chunking, ChromaDB storage, retrieval, and UI citations
- [x] Programmatic citation verification + similarity-threshold refusal for missing information

## Streamlit UI (5 Pages)
- [x] Page 1: Main Dashboard (`ui/dashboard.py`)
- [x] Page 2: Document Library (`ui/documents.py`)
- [x] Page 3: AI Knowledge Assistant (`ui/assistant.py`)
- [x] Page 4: Evaluation Lab (`ui/evaluation.py`)
- [x] Page 5: System & Privacy (`ui/system_privacy.py`)
- [x] Headless HTTP 200 startup verified

## Evaluation (Part B)
- [x] 25 manually authored questions (10 Easy, 10 Hard, 5 Unanswerable) in `evaluation/questions.json`
- [x] Baseline (500 tok) vs. Experiment (800 tok) executed on identical 25 questions
- [x] Accuracy, Citation Accuracy, Hallucination Rate, Latency, Python RSS, and Ollama Process RAM measured
- [x] Failure analysis exported (`evaluation/results/failure_analysis.md`, `failure_analysis.json`)

## Research & Company Alignment (Part C)
- [x] 25 verified Indian Private / Deemed-to-be Universities scored on 100-point rubric (`research/universities.csv`, `universities.xlsx`, `sources.csv`)
- [x] Top 5 Analysis PDF (`research/top_5_analysis.pdf`)
- [x] REDUCATE.AI & PLANTO.AI alignment PDF (`documentation/company_product_alignment.pdf`)

## Pitch, Documentation & QA (Part D)
- [x] 3-minute pitch script, storyboard, and recording checklist (`pitch/`)
- [x] One-page work report (`documentation/one_page_work_report.pdf`, verified 1 page)
- [x] Comprehensive `README.md`, `.gitignore`, `.env.example`, pinned `requirements.txt`
- [x] Automated `pytest` suite passing (`10 passed`)
- [ ] Optional before final upload: Capture live UI screenshots into `assets/screenshots/` and record 3-minute walkthrough video locally following `pitch/recording_checklist.md`
