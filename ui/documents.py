"""Document Library page for uploading, indexing, inspecting, and deleting PDFs."""

from __future__ import annotations

from pathlib import Path
import streamlit as st

from core.pdf_processor import PDFValidationError
from core.rag_pipeline import CampusMindPipeline


def render_documents(pipeline: CampusMindPipeline) -> None:
    """Render Page 2: Document Library."""
    st.header("Document Library")
    st.caption(
        "Upload academic PDFs, inspect page-level extraction metadata, and manage local ChromaDB indexing."
    )

    with st.expander("Upload & Index New PDF", expanded=True):
        c1, c2 = st.columns([2, 1])
        with c1:
            uploaded = st.file_uploader(
                "Select a PDF document (up to 100 MB)",
                type=["pdf"],
                help="Text-based PDFs are extracted page-by-page with original page numbers preserved.",
            )
        with c2:
            chunk_size = st.number_input(
                "Chunk Size (tokens)",
                min_value=150,
                max_value=1500,
                value=pipeline.config.chunk_size_tokens,
                step=50,
            )
            chunk_overlap = st.number_input(
                "Chunk Overlap (tokens)",
                min_value=0,
                max_value=400,
                value=pipeline.config.chunk_overlap_tokens,
                step=25,
            )

        if uploaded is not None:
            if st.button("Validate & Index Document", type="primary"):
                progress_bar = st.progress(0.0, text="Validating PDF...")
                try:
                    saved_path = pipeline.save_uploaded_bytes(uploaded.getvalue(), uploaded.name)
                    record = pipeline.ingest_pdf(
                        saved_path,
                        chunk_size_tokens=int(chunk_size),
                        chunk_overlap_tokens=int(chunk_overlap),
                        progress_callback=lambda msg, pct: progress_bar.progress(pct, text=msg),
                    )
                    st.success(
                        f"Indexed **{record.filename}** ({record.page_count} pages, {record.chunk_count} chunks)."
                    )
                    st.rerun()
                except PDFValidationError as exc:
                    progress_bar.empty()
                    st.error(f"Validation failed: {exc}")
                except Exception as exc:
                    progress_bar.empty()
                    st.error(f"Indexing failed: {exc}")

    # Quick-load verified sample document if present on disk and not yet indexed
    sample_pdf = pipeline.config.project_root / "documents" / "sample" / "AICTE_UG_CSE.pdf"
    if sample_pdf.exists():
        docs_existing = pipeline.registry.list_documents()
        if not any(d.filename == sample_pdf.name for d in docs_existing):
            st.info(
                f"Official sample curriculum detected: `{sample_pdf.name}`. "
                "Click below to index it into your local knowledge base."
            )
            if st.button("Index Official AICTE UG CSE Curriculum PDF"):
                progress_bar = st.progress(0.0, text="Indexing official sample PDF...")
                try:
                    rec = pipeline.ingest_pdf(
                        sample_pdf,
                        progress_callback=lambda msg, pct: progress_bar.progress(pct, text=msg),
                    )
                    st.success(f"Indexed **{rec.filename}** ({rec.page_count} pages, {rec.chunk_count} chunks).")
                    st.rerun()
                except Exception as exc:
                    progress_bar.empty()
                    st.error(f"Failed to index sample PDF: {exc}")

    st.divider()
    st.subheader("Indexed Documents")

    records = pipeline.registry.list_documents()
    if not records:
        st.info("No documents in the library yet. Upload a PDF above or index the sample curriculum.")
        return

    for rec in records:
        size_kb = rec.file_size_bytes / 1024
        with st.container(border=True):
            top_l, top_r = st.columns([3, 1])
            with top_l:
                st.markdown(f"### {rec.filename}")
                st.caption(
                    f"ID: `{rec.doc_id}` | Status: **{rec.status.upper()}** | "
                    f"Size: {size_kb:.1f} KB | Pages: **{rec.page_count}** "
                    f"(Non-empty: {rec.non_empty_pages}) | Chunks: **{rec.chunk_count}** "
                    f"(Config: {rec.chunk_size_tokens}/{rec.chunk_overlap_tokens})"
                )
                if rec.empty_pages:
                    st.caption(f"Empty pages detected: {rec.empty_pages[:15]}")
            with top_r:
                if st.button("Re-index", key=f"reindex_{rec.doc_id}", use_container_width=True):
                    try:
                        with st.spinner("Re-indexing..."):
                            pipeline.reindex_document(rec.doc_id)
                        st.success("Re-indexed successfully.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Re-index failed: {exc}")
                if st.button("Delete", key=f"delete_{rec.doc_id}", use_container_width=True):
                    pipeline.delete_document(rec.doc_id, remove_file=False)
                    st.success(f"Deleted {rec.filename} from index.")
                    st.rerun()
