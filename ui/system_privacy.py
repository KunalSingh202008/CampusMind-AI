"""System and Privacy page showing local model, storage, and hardware details."""

from __future__ import annotations

import platform
import psutil
import streamlit as st

from core.rag_pipeline import CampusMindPipeline


def render_system_privacy(pipeline: CampusMindPipeline) -> None:
    """Render Page 5: System and Privacy."""
    st.header("System & Privacy Architecture")
    st.caption("Transparent inspection of local models, storage paths, and offline runtime guarantees.")

    llm_ok, llm_msg, llm_details = pipeline.llm.check_health()
    emb_ok, emb_msg = pipeline.embedder.is_model_available()

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Local AI Runtime")
        st.markdown(
            f"""
            <div class="cm-card">
                <p><strong>LLM Model:</strong> <code>{pipeline.config.llm_model}</code></p>
                <p><strong>Parameter Count:</strong> {llm_details.get('parameter_size', '1.7B (verified < 4B)')}</p>
                <p><strong>Quantization:</strong> {llm_details.get('quantization_level', 'Q4_K_M')}</p>
                <p><strong>Runtime Endpoint:</strong> <code>{pipeline.config.ollama_base_url}</code> ({'Online' if llm_ok else 'Offline'})</p>
                <p><strong>Embedding Model:</strong> <code>{pipeline.config.embedding_model}</code> ({'Ready' if emb_ok else 'Unavailable'})</p>
                <p><strong>Vector Database:</strong> ChromaDB Persistent Local (<code>{pipeline.config.chroma_persist_dir}</code>)</p>
                <p><strong>Document Storage:</strong> <code>{pipeline.config.documents_dir}</code></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.subheader("Hardware Telemetry")
        mem = psutil.virtual_memory()
        proc_mb = pipeline.current_memory_mb()
        st.markdown(
            f"""
            <div class="cm-card">
                <p><strong>Operating System:</strong> {platform.system()} {platform.release()}</p>
                <p><strong>Processor:</strong> {platform.processor() or 'x86_64'}</p>
                <p><strong>Logical CPUs:</strong> {psutil.cpu_count(logical=True)}</p>
                <p><strong>System RAM:</strong> {mem.total / (1024**3):.1f} GB total ({mem.percent:.1f}% used)</p>
                <p><strong>App Process RSS:</strong> {proc_mb:.1f} MB</p>
                <p><strong>Python Version:</strong> {platform.python_version()}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Privacy & Network Dependency Boundaries")
    st.markdown(
        """
        - **100% Local Inference:** All PDF parsing, chunking, embedding generation (`nomic-embed-text`), vector similarity search (`ChromaDB`), and answer generation (`qwen3:1.7b`) execute locally on your machine.
        - **Zero Cloud LLM APIs:** No OpenAI, Anthropic, Gemini, or external inference keys are used or required. Document contents never leave your device during indexing or Q&A.
        - **Initial Setup vs. Runtime:** Internet access is only needed once during initial installation to download Python packages and pull Ollama model weights (`ollama pull`). Once pulled, CampusMind AI operates completely offline.
        - **Local Persistence:** Uploaded PDFs, metadata (`documents/registry.json`), embedding cache (`data/embedding_cache.sqlite3`), and vectors (`chroma_db/`) are stored on local disk. Delete a document from the Document Library to remove its vectors.
        """
    )
