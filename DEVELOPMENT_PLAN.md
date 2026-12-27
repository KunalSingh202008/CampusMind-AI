# Development Plan: CampusMind AI

## Phases
1. **Environment Audit:** Verify Python 3.12, Ollama, pull `qwen3:1.7b` and `nomic-embed-text`, create `.venv`, install pinned dependencies.
2. **Planning:** Write `PRD.md`, `ARCHITECTURE.md`, `DEVELOPMENT_PLAN.md`, `ACCEPTANCE_CRITERIA.md`, `progress.txt`.
3. **Document Acquisition:** Download and verify an official >= 40-page public university/AICTE curriculum PDF; record manifest in `documents/source_manifest.json`.
4. **Core RAG Implementation (`core/`):** Build config, PDF processor, chunker, local embeddings, ChromaDB vector store, retriever, local LLM client, citation verifier, and RAG pipeline.
5. **Streamlit Frontend (`app.py`, `ui/`):** Build 5-page SaaS-grade UI with custom CSS, dark/light-friendly styling, Plotly charts, and live Ollama/ChromaDB integration.
6. **Evaluation Framework (`evaluation/`):** Author 25 ground-truth questions (10 Easy, 10 Hard, 5 Unanswerable) from the verified PDF, run Baseline (500/100/4) and Experiment (800/100/4), score outputs, and generate failure analysis.
7. **University Research (`research/`):** Research 25 verified Indian private universities with public URLs, score on 100-point rubric, export CSV, XLSX, sources CSV, and `top_5_analysis.pdf`.
8. **Company Alignment (`documentation/company_product_alignment.pdf`):** Research live `reducate.ai` and `planto.ai` websites and write evidence-based alignment report.
9. **Pitch & Documentation (`pitch/`, `documentation/`, `README.md`):** Write 3-minute pitch script, storyboard, recording checklist, architecture/methodology/privacy docs, README, and `one_page_work_report.pdf`.
10. **QA & Final Verification:** Write and run `pytest` suite covering all 16 required test areas, launch Streamlit app to verify startup and rendering, and verify Definition of Done.
