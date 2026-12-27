"""Comprehensive automated tests for CampusMind AI."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pymupdf
import pytest
import requests

from core.chunking import chunk_document_pages, chunk_page_text, estimate_tokens
from core.citations import build_and_verify_citations, extract_page_references, verify_passage_on_page
from core.config import AppConfig
from core.embeddings import EmbeddingError, LocalEmbeddingClient
from core.llm import LLMError, LocalLLMClient
from core.pdf_processor import (
    DocumentRecord,
    DocumentRegistry,
    PDFValidationError,
    extract_pdf_pages,
    validate_pdf_bytes,
)
from core.rag_pipeline import CampusMindPipeline
from core.retrieval import SemanticRetriever
from core.vector_store import VectorStore
from evaluation.metrics import QuestionEvalRecord, compute_aggregate_metrics, score_question_response


def _create_sample_pdf(path: Path, pages_text: list[str]) -> Path:
    doc = pymupdf.open()
    for text in pages_text:
        page = doc.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(50, 50, 540, 780), text)
    doc.save(str(path))
    doc.close()
    return path


def test_pdf_extraction_and_page_number_preservation(tmp_path: Path) -> None:
    pdf_path = _create_sample_pdf(
        tmp_path / "curriculum.pdf",
        [
            "Page one introduces B.Tech CSE with 163 total credits.",
            "",  # Empty page
            "Page three covers Operating Systems and Machine Learning.",
        ],
    )
    res = extract_pdf_pages(pdf_path)
    assert res.page_count == 3
    assert res.non_empty_pages == 2
    assert res.empty_pages == [2]
    assert res.pages[0].page_number == 1
    assert "163 total credits" in res.pages[0].text
    assert res.pages[2].page_number == 3
    assert "Operating Systems" in res.pages[2].text


def test_pdf_validation_rejects_invalid_files(tmp_path: Path) -> None:
    with pytest.raises(PDFValidationError):
        validate_pdf_bytes(b"not a pdf", "notes.txt")
    with pytest.raises(PDFValidationError):
        validate_pdf_bytes(b"", "empty.pdf")
    with pytest.raises(PDFValidationError):
        validate_pdf_bytes(b"<html>fake</html>", "fake.pdf")


def test_chunk_creation_and_metadata(tmp_path: Path) -> None:
    pdf_path = _create_sample_pdf(
        tmp_path / "syllabus.pdf",
        [
            " ".join([f"Sentence {i} discusses data structures and algorithms." for i in range(45)]),
            "Second page discusses database normalization and SQL.",
        ],
    )
    ext = extract_pdf_pages(pdf_path)
    chunks = chunk_document_pages(
        ext.pages, doc_id=ext.doc_id, filename=ext.filename, chunk_size_tokens=150, chunk_overlap_tokens=30
    )
    assert len(chunks) >= 3
    assert all(c.doc_id == ext.doc_id for c in chunks)
    assert all(c.filename == "syllabus.pdf" for c in chunks)
    assert any(c.page_number == 1 for c in chunks)
    assert any(c.page_number == 2 for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_embedding_generation_and_cache(tmp_path: Path) -> None:
    client = LocalEmbeddingClient(cache_path=tmp_path / "cache.sqlite3")
    with patch("core.embeddings.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.raise_for_status = lambda: None
        mock_post.return_value.json.return_value = {"embeddings": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]}

        vecs1 = client.embed_texts(["alpha", "beta"])
        assert len(vecs1) == 2
        assert mock_post.call_count == 1

        # Second call should hit SQLite cache and make 0 HTTP calls
        vecs2 = client.embed_texts(["alpha", "beta"])
        assert vecs2 == vecs1
        assert mock_post.call_count == 1


def test_vector_insertion_duplicate_prevention_and_deletion(tmp_path: Path) -> None:
    store = VectorStore(persist_dir=tmp_path / "chroma", collection_name="test_col")
    chunks = chunk_page_text(
        "AICTE mandates a three-week student induction program.",
        doc_id="doc_abc",
        filename="test.pdf",
        page_number=19,
    )
    vecs = [[0.9, 0.1, 0.0] for _ in chunks]

    inserted1 = store.upsert_chunks(chunks, vecs, replace_existing=True)
    inserted2 = store.upsert_chunks(chunks, vecs, replace_existing=True)
    assert inserted1 == len(chunks)
    assert inserted2 == len(chunks)
    assert store.count_chunks("doc_abc") == len(chunks)

    results = store.query([0.9, 0.1, 0.0], top_k=2, doc_id="doc_abc")
    assert len(results) == 1
    assert results[0].page_number == 19
    assert results[0].filename == "test.pdf"

    deleted = store.delete_document("doc_abc")
    assert deleted == len(chunks)
    assert store.count_chunks("doc_abc") == 0


def test_citation_verification_and_hallucination_guard() -> None:
    from core.vector_store import RetrievedChunk

    chunk = RetrievedChunk(
        chunk_id="doc_1_p15_c0",
        doc_id="doc_1",
        filename="aicte.pdf",
        page_number=15,
        chunk_index=0,
        text="The total number of credits proposed for B.Tech CSE is 163.",
        distance=0.12,
        similarity=0.88,
    )
    page_lookup = {("doc_1", 15): "Some header\nThe total number of credits proposed for B.Tech CSE is 163.\nFooter"}

    valid_report = build_and_verify_citations("The total is 163 credits [Page 15].", [chunk], page_lookup)
    assert valid_report.is_citation_valid is True
    assert valid_report.unverified_claimed_pages == []

    bad_report = build_and_verify_citations("The total is 163 credits [Page 99].", [chunk], page_lookup)
    assert bad_report.is_citation_valid is False
    assert bad_report.unverified_claimed_pages == [99]


def test_missing_document_and_unanswerable_refusal(tmp_path: Path) -> None:
    cfg = AppConfig()
    cfg.chroma_collection_name = "test_empty_col"
    pipeline = CampusMindPipeline(config=cfg)
    # Point vector store & registry to tmp_path so workspace state is untouched
    pipeline.vector_store = VectorStore(persist_dir=tmp_path / "chroma", collection_name="empty")
    pipeline.registry = DocumentRegistry(tmp_path / "reg.json")
    pipeline.retriever = SemanticRetriever(pipeline.embedder, pipeline.vector_store, top_k=4, similarity_threshold=0.5)

    resp_missing = pipeline.answer_question("What is the total credit count?")
    assert resp_missing.refused is True
    assert "No indexed documents" in resp_missing.answer

    # Insert unrelated chunk and test similarity-threshold refusal
    chunks = chunk_page_text("Operating systems manage CPU scheduling and memory.", "doc_os", "os.pdf", 10)
    pipeline.vector_store.upsert_chunks(chunks, [[1.0, 0.0, 0.0]])
    with patch.object(pipeline.embedder, "embed_query", return_value=[0.0, 1.0, 0.0]):
        resp_unans = pipeline.answer_question("What is the hostel mess fee?", similarity_threshold=0.5)
        assert resp_unans.refused is True
        assert "could not find sufficient evidence" in resp_unans.answer.lower()


def test_llm_failure_handling() -> None:
    llm = LocalLLMClient(model="qwen3:1.7b", timeout_seconds=1)
    with patch("core.llm.requests.post", side_effect=requests.Timeout("timed out")):
        with pytest.raises(LLMError, match="timed out"):
            llm.generate_grounded_answer("Question?", "Evidence")


def test_evaluation_calculations() -> None:
    q_easy = {
        "question_id": "Q01",
        "answerable": True,
        "ground_truth_pages": [15],
        "evaluation_criteria": ["163"],
    }
    ok, cit_ok, hal, _ = score_question_response(q_easy, "Total is 163 credits [Page 15].", False, [15], [15], [])
    assert ok and cit_ok and not hal

    q_unans = {"question_id": "Q21", "answerable": False, "ground_truth_pages": [], "evaluation_criteria": ["refusal"]}
    ok_u, cit_u, hal_u, _ = score_question_response(q_unans, "Not found in document.", True, [], [], [])
    assert ok_u and cit_u and not hal_u

    recs = [
        QuestionEvalRecord("Q01", "easy", "q1", "163", "163", True, False, [15], [15], [15], [], 1.5, 1.0, 150.0, True, True, False),
        QuestionEvalRecord("Q21", "unanswerable", "q2", "refuse", "refuse", False, True, [], [], [], [], 0.2, 0.0, 152.0, True, True, False),
    ]
    agg = compute_aggregate_metrics(recs)
    assert agg["overall_accuracy_pct"] == 100.0
    assert agg["hallucination_rate_pct"] == 0.0
    assert agg["peak_memory_mb"] == 152.0


def test_memory_monitoring_and_app_imports() -> None:
    mem = CampusMindPipeline.current_memory_mb()
    assert mem > 0.0
    import app  # noqa: F401
    import ui.dashboard  # noqa: F401
    import ui.documents  # noqa: F401
    import ui.assistant  # noqa: F401
    import ui.evaluation  # noqa: F401
    import ui.system_privacy  # noqa: F401
