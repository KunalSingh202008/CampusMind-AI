"""AI Knowledge Assistant conversational page with verified page citations."""

from __future__ import annotations

import json
from pathlib import Path
import streamlit as st

from core.rag_pipeline import CampusMindPipeline


def _load_sample_questions(project_root: Path) -> list[str]:
    q_file = project_root / "evaluation" / "questions.json"
    if q_file.exists():
        try:
            data = json.loads(q_file.read_text(encoding="utf-8"))
            questions = [item["question"] for item in data if item.get("difficulty") in ("easy", "hard")]
            if questions:
                return questions[:4]
        except Exception:
            pass
    return [
        "What is the total number of credits required for the B.Tech CSE degree?",
        "What topics are covered in the Data Structures & Algorithms course?",
        "What is the structure of the mandatory 3-week Student Induction Program?",
        "What is the hostel mess fee per semester at IIT Bombay?",  # Tests refusal
    ]


def _render_citations(citations: list, retrieval_max_sim: float) -> None:
    if not citations:
        return
    with st.expander(f"Source Evidence ({len(citations)} verified passage(s) | max similarity {retrieval_max_sim:.2f})", expanded=False):
        for idx, cit in enumerate(citations, start=1):
            badge = "Verified on Page" if cit.verified_in_page_text else "Unverified"
            st.markdown(
                f"""
                <div class="cm-citation-card">
                    <strong>Source {idx}:</strong> {cit.filename} &mdash;
                    <strong>Page {cit.page_number}</strong>
                    &bull; Similarity: <code>{cit.similarity:.3f}</code>
                    &bull; <span class="cm-badge-ok">{badge} {cit.page_number}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.text(cit.passage)


def render_assistant(pipeline: CampusMindPipeline) -> None:
    """Render Page 3: AI Knowledge Assistant."""
    st.header("AI Knowledge Assistant")
    st.caption(
        "Answers are generated exclusively from your locally indexed PDFs with page-level citations."
    )

    docs = [d for d in pipeline.registry.list_documents() if d.status == "indexed"]
    if not docs:
        st.warning(
            "No indexed documents found. Go to **Document Library** to upload or index a PDF first."
        )
        return

    ctrl1, ctrl2, ctrl3 = st.columns([2, 1, 1])
    with ctrl1:
        doc_options = {"All Indexed Documents": None}
        for d in docs:
            doc_options[f"{d.filename} ({d.page_count} pages)"] = d.doc_id
        selected_label = st.selectbox("Scope", options=list(doc_options.keys()))
        selected_doc_id = doc_options[selected_label]
    with ctrl2:
        top_k = st.slider("Top-K Passages", min_value=1, max_value=8, value=pipeline.config.retrieval_top_k)
    with ctrl3:
        threshold = st.slider(
            "Similarity Threshold",
            min_value=0.10,
            max_value=0.80,
            value=float(pipeline.config.similarity_threshold),
            step=0.05,
        )

    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    top_bar_l, top_bar_r = st.columns([4, 1])
    with top_bar_r:
        if st.button("Clear Conversation", use_container_width=True):
            st.session_state["chat_messages"] = []
            st.rerun()

    # Suggested questions
    samples = _load_sample_questions(pipeline.config.project_root)
    st.markdown("**Suggested Questions from Indexed Document:**")
    sample_cols = st.columns(len(samples))
    queued_question: str | None = None
    for idx, q_text in enumerate(samples):
        with sample_cols[idx]:
            if st.button(q_text[:52] + ("..." if len(q_text) > 52 else ""), key=f"sample_q_{idx}", use_container_width=True):
                queued_question = q_text

    # Render history
    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                meta = msg.get("meta", {})
                if meta:
                    st.caption(
                        f"Response time: {meta.get('response_time', 0):.2f}s | "
                        f"Generation: {meta.get('gen_time', 0):.2f}s | "
                        f"Refused: {'Yes' if meta.get('refused') else 'No'}"
                    )
                _render_citations(msg.get("citations", []), meta.get("max_sim", 0.0))

    user_input = st.chat_input("Ask a question about your indexed university documents...")
    active_question = queued_question or user_input

    if active_question:
        st.session_state["chat_messages"].append({"role": "user", "content": active_question})
        with st.chat_message("user"):
            st.markdown(active_question)

        with st.chat_message("assistant"):
            with st.spinner("Retrieving local passages and generating grounded answer..."):
                try:
                    history_for_llm = [
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state["chat_messages"][:-1]
                    ]
                    resp = pipeline.answer_question(
                        question=active_question,
                        doc_id=selected_doc_id,
                        chat_history=history_for_llm,
                        top_k=int(top_k),
                        similarity_threshold=float(threshold),
                    )
                    if resp.refused:
                        st.info(resp.answer)
                    else:
                        st.markdown(resp.answer)

                    if resp.citation_report.unverified_claimed_pages:
                        st.warning(
                            f"Citation guard flagged unverified page numbers: {resp.citation_report.unverified_claimed_pages}"
                        )

                    st.caption(
                        f"Response time: {resp.response_time_seconds:.2f}s | "
                        f"Generation: {resp.generation_time_seconds:.2f}s | "
                        f"Refused: {'Yes' if resp.refused else 'No'}"
                    )
                    _render_citations(resp.citations, resp.retrieval.max_similarity)

                    st.session_state["chat_messages"].append(
                        {
                            "role": "assistant",
                            "content": resp.answer,
                            "citations": resp.citations,
                            "meta": {
                                "response_time": resp.response_time_seconds,
                                "gen_time": resp.generation_time_seconds,
                                "refused": resp.refused,
                                "max_sim": resp.retrieval.max_similarity,
                            },
                        }
                    )
                except Exception as exc:
                    st.error(f"Assistant error: {exc}")
