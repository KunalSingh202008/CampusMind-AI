"""Main Streamlit entry point for CampusMind AI."""

from __future__ import annotations

import streamlit as st

from core.rag_pipeline import CampusMindPipeline
from ui.assistant import render_assistant
from ui.dashboard import render_dashboard
from ui.documents import render_documents
from ui.evaluation import render_evaluation
from ui.styles import inject_custom_css
from ui.system_privacy import render_system_privacy

st.set_page_config(
    page_title="CampusMind AI | Private On-Device University Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_pipeline() -> CampusMindPipeline:
    return CampusMindPipeline()


def main() -> None:
    pipeline = get_pipeline()

    with st.sidebar:
        st.markdown("## 🎓 CampusMind AI")
        st.caption("Private On-Device University Knowledge Assistant")
        st.divider()

        pages = [
            "Main Dashboard",
            "Document Library",
            "AI Knowledge Assistant",
            "Evaluation Lab",
            "System & Privacy",
        ]
        default_idx = 0
        if "nav_page" in st.session_state and st.session_state["nav_page"] in pages:
            default_idx = pages.index(st.session_state["nav_page"])

        selected = st.radio("Navigation", pages, index=default_idx, label_visibility="collapsed")
        st.session_state["nav_page"] = selected

        st.divider()
        theme_mode = st.selectbox("Theme", ["Dark", "Light"], index=0)
        inject_custom_css(theme_mode)

        st.divider()
        st.caption(f"LLM: `{pipeline.config.llm_model}` (<4B)")
        st.caption(f"Embeddings: `{pipeline.config.embedding_model}`")
        st.caption("Mode: 100% Local / Offline Inference")

    if selected == "Main Dashboard":
        render_dashboard(pipeline)
    elif selected == "Document Library":
        render_documents(pipeline)
    elif selected == "AI Knowledge Assistant":
        render_assistant(pipeline)
    elif selected == "Evaluation Lab":
        render_evaluation(pipeline)
    elif selected == "System & Privacy":
        render_system_privacy(pipeline)


if __name__ == "__main__":
    main()
