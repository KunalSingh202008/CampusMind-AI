# Acceptance Criteria: CampusMind AI

- [ ] Qualifying local LLM `< 4B` parameters (`qwen3:1.7b`) running via local Ollama.
- [ ] Local embedding model (`nomic-embed-text`) running via local Ollama.
- [ ] Zero paid API keys or cloud LLM calls.
- [ ] Official public PDF >= 40 pages downloaded and verified in `documents/`.
- [ ] Page numbers preserved across extraction, chunking, storage, retrieval, and UI citations.
- [ ] Refusal returned when retrieved evidence is below threshold or absent.
- [ ] 5-page Streamlit UI launches cleanly and displays real measured state.
- [ ] 25 manually authored evaluation questions (10 Easy, 10 Hard, 5 Unanswerable) evaluated in Baseline (500) and Experiment (800).
- [ ] Accuracy, citation accuracy, hallucination rate, latency, and RAM measured and saved to `evaluation/results/`.
- [ ] 3 worst failures analyzed in detail.
- [ ] 25 verified Indian private universities scored with source URLs exported to `research/universities.csv`, `research/universities.xlsx`, `research/sources.csv`, and `research/top_5_analysis.pdf`.
- [ ] `documentation/company_product_alignment.pdf` grounded in live `reducate.ai` and `planto.ai` research.
- [ ] `pitch/` files (`pitch_script.md`, `storyboard.md`, `recording_checklist.md`) complete.
- [ ] `documentation/one_page_work_report.pdf` complete with actual recorded time.
- [ ] Automated `pytest` suite passes.
