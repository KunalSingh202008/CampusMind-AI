"""Main Dashboard page for CampusMind AI."""

from __future__ import annotations

import streamlit as st

from core.rag_pipeline import CampusMindPipeline


def render_dashboard(pipeline: CampusMindPipeline) -> None:
    """Render Page 1: Main Dashboard with live local status and metrics."""
    llm_ok, llm_msg, llm_details = pipeline.llm.check_health()
    emb_ok, emb_msg = pipeline.embedder.is_model_available()
    docs = pipeline.registry.list_documents()
    indexed_docs = [d for d in docs if d.status == "indexed"]
    total_pages = sum(d.page_count for d in indexed_docs)
    total_chunks = pipeline.vector_store.count_chunks()

    status_badge = (
        '<span class="cm-badge-ok">100% Local &bull; On-Device Inference Ready</span>'
        if (llm_ok and emb_ok)
        else '<span class="cm-badge-warn">Local Model Setup Required</span>'
    )

    st.markdown(
        f"""
        <div class="cm-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem;">
                <div>
                    <p class="cm-hero-title">CampusMind AI</p>
                    <p class="cm-hero-sub">Your University Knowledge. Your Device. Your Control.</p>
                </div>
                <div>{status_badge}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f"""
            <div class="cm-card">
                <div class="cm-metric-label">Generation LLM</div>
                <div class="cm-metric-value" style="font-size:1.2rem;">{pipeline.config.llm_model}</div>
                <div style="font-size:0.8rem; margin-top:0.25rem;">
                    {"Online locally" if llm_ok else "Unavailable"} &bull; {llm_details.get("parameter_size", "<4B")}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
            <div class="cm-card">
                <div class="cm-metric-label">Embedding Model</div>
                <div class="cm-metric-value" style="font-size:1.2rem;">{pipeline.config.embedding_model}</div>
                <div style="font-size:0.8rem; margin-top:0.25rem;">
                    {"Ready locally" if emb_ok else "Unavailable"}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""
            <div class="cm-card">
                <div class="cm-metric-label">Indexed Documents</div>
                <div class="cm-metric-value">{len(indexed_docs)}</div>
                <div style="font-size:0.8rem; margin-top:0.25rem;">{total_pages} PDF pages</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""
            <div class="cm-card">
                <div class="cm-metric-label">Vector Chunks</div>
                <div class="cm-metric-value">{total_chunks}</div>
                <div style="font-size:0.8rem; margin-top:0.25rem;">ChromaDB local store</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if not llm_ok or not emb_ok:
        st.warning(
            f"**Local Ollama Check:** {llm_msg if not llm_ok else ''} {emb_msg if not emb_ok else ''}\n\n"
            f"Run `ollama pull {pipeline.config.llm_model}` and `ollama pull {pipeline.config.embedding_model}`."
        )

    left, right = st.columns([1.3, 1])
    with left:
        st.subheader("Quick-Start Actions")
        q1, q2, q3 = st.columns(3)
        with q1:
            if st.button("Upload / Index PDFs", use_container_width=True):
                st.session_state["nav_page"] = "Document Library"
                st.rerun()
        with q2:
            if st.button("Ask AI Assistant", use_container_width=True):
                st.session_state["nav_page"] = "AI Knowledge Assistant"
                st.rerun()
        with q3:
            if st.button("View Evaluation Lab", use_container_width=True):
                st.session_state["nav_page"] = "Evaluation Lab"
                st.rerun()

        st.markdown(
            f"""
            <div class="cm-card" style="margin-top:0.75rem;">
                <div class="cm-metric-label">Local Storage & Privacy Status</div>
                <p style="margin:0.4rem 0 0 0; font-size:0.9rem;">
                    &bull; <strong>Vector Store:</strong> <code>{pipeline.config.chroma_persist_dir}</code><br/>
                    &bull; <strong>Document Vault:</strong> <code>{pipeline.config.documents_dir}</code><br/>
                    &bull; <strong>External LLM Calls:</strong> None (0 cloud API dependencies)
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.subheader("Recent Activity")
        events = pipeline.activity.read_events(limit=8)
        if not events:
            st.info("No recent activity recorded yet. Index a PDF or ask a question to begin.")
        else:
            for ev in events:
                st.markdown(
                    f"""
                    <div class="cm-card" style="padding:0.7rem 0.95rem;">
                        <div style="font-size:0.82rem; font-weight:600;">{ev.get('event', '')}</div>
                        <div style="font-size:0.82rem; opacity:0.85;">{ev.get('detail', '')}</div>
                        <div style="font-size:0.72rem; opacity:0.6; margin-top:0.2rem;">{ev.get('timestamp', '')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
