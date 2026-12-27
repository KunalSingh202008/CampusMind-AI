# Evaluation Methodology & Metric Definitions

## 1. Benchmark Design
- **Document:** Official AICTE *Model Curriculum for UG Degree Course in Computer Science and Engineering (2022)* (`AICTE_UG_CSE.pdf`, 218 pages).
- **Question Set (`evaluation/questions.json`):** 25 manually authored questions directly verified against the PDF:
  - **10 Easy (`Q01`–`Q10`):** Direct single-page factual lookups (credits, committee chair, induction duration, grade mapping).
  - **10 Hard (`Q11`–`Q20`):** Multi-part, tabular, or cross-section questions (NEP2020 exit criteria, Graduate Attribute mappings, micro-specialization rules, ML reference books).
  - **5 Unanswerable (`Q21`–`Q25`):** Questions about tuition fees, JEE cutoffs, placement CTC, GPU procurement, and 2025 convocation dates — all confirmed absent from the 2022 curriculum PDF.

## 2. Metric Definitions
- **Accuracy (%):** `(Correct answers / 25) × 100`. For answerable questions, key ground-truth facts must appear without false refusal. For unanswerable questions, an explicit refusal without fabricated facts counts as correct.
- **Easy / Hard / Refusal Accuracy (%):** Subset accuracy on the 10 Easy, 10 Hard, and 5 Unanswerable questions respectively.
- **Citation Accuracy (%):** Percentage of answerable questions where (a) retrieval captured the ground-truth page (±1 page tolerance for multi-page tables) and (b) zero unverified/hallucinated page numbers were cited by the LLM.
- **Hallucination Rate (%):** Percentage of all 25 questions exhibiting an unsupported factual assertion — specifically failing to refuse an unanswerable question or citing page numbers absent from retrieved evidence.
- **Latency & Memory:** End-to-end wall-clock response time (mean and median in seconds) and memory breakdown via `psutil`:
  - **Python App RSS (MB):** `psutil.Process(os.getpid()).memory_info().rss` measured during each evaluation query (captures Streamlit/Python + ChromaDB client + PyMuPDF).
  - **Ollama Process RSS (MB):** Sum of RSS across active `ollama*` / `llama*` host processes (`measure_memory_breakdown()`), plus GPU VRAM allocation when loaded on the RTX 3050 (6 GB).
  - **System RAM (MB):** Overall host RAM usage via `psutil.virtual_memory().used`.

## 3. Controlled Experiment (Before-and-After)
- **Baseline:** `chunk_size=500`, `overlap=100`, `top_k=4`, `qwen3:1.7b`, `nomic-embed-text`.
- **Experiment:** `chunk_size=800`, `overlap=100`, `top_k=4`, `qwen3:1.7b`, `nomic-embed-text`.
- Only `chunk_size` changes; all other parameters, questions, and prompts remain identical.
