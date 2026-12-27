"""End-to-end local RAG pipeline orchestrating ingestion, retrieval, generation, and citations."""

from __future__ import annotations

import logging
import os
import shutil
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import psutil

from core.activity import ActivityLogger
from core.chunking import chunk_document_pages
from core.citations import CitationVerificationReport, VerifiedCitation, build_and_verify_citations
from core.config import AppConfig, get_config
from core.embeddings import LocalEmbeddingClient
from core.llm import LocalLLMClient
from core.pdf_processor import (
    DocumentExtractionResult,
    DocumentRecord,
    DocumentRegistry,
    PDFValidationError,
    compute_sha256,
    extract_pdf_pages,
    validate_pdf_bytes,
)
from core.retrieval import RetrievalOutput, SemanticRetriever
from core.vector_store import VectorStore

logger = logging.getLogger(__name__)

REFUSAL_MESSAGE = (
    "I could not find sufficient evidence in the supplied document(s) to answer this question."
)


@dataclass
class QueryResponse:
    """Complete response returned by CampusMindPipeline.answer_question."""

    question: str
    answer: str
    refused: bool
    citations: list[VerifiedCitation]
    citation_report: CitationVerificationReport
    retrieval: RetrievalOutput
    response_time_seconds: float
    generation_time_seconds: float
    memory_mb: float
    error: str = ""


class CampusMindPipeline:
    """Coordinates PDF ingestion, local embeddings, ChromaDB retrieval, and Ollama Qwen3."""

    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or get_config()
        self.registry = DocumentRegistry(self.config.registry_path)
        self.embedder = LocalEmbeddingClient(
            base_url=self.config.ollama_base_url,
            model=self.config.embedding_model,
            cache_path=self.config.embedding_cache_path,
        )
        self.vector_store = VectorStore(
            persist_dir=self.config.chroma_persist_dir,
            collection_name=self.config.chroma_collection_name,
        )
        self.retriever = SemanticRetriever(
            embedder=self.embedder,
            vector_store=self.vector_store,
            top_k=self.config.retrieval_top_k,
            similarity_threshold=self.config.similarity_threshold,
        )
        self.llm = LocalLLMClient(
            base_url=self.config.ollama_base_url,
            model=self.config.llm_model,
            timeout_seconds=self.config.llm_timeout_seconds,
            temperature=self.config.llm_temperature,
        )
        self.activity = ActivityLogger(self.config.activity_log_path)
        self._page_cache: dict[tuple[str, int], str] = {}

    @staticmethod
    def current_memory_mb() -> float:
        """Measure current Python process RSS memory in MB."""
        proc = psutil.Process(os.getpid())
        return proc.memory_info().rss / (1024 * 1024)

    @staticmethod
    def measure_memory_breakdown() -> dict[str, float]:
        """Measure Python RSS, Ollama process(es) RSS, combined, and system RAM in MB."""
        py_mb = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
        ollama_mb = 0.0
        for proc in psutil.process_iter(["name", "memory_info"]):
            try:
                name = (proc.info.get("name") or "").lower()
                if "ollama" in name or "llama" in name:
                    mem_info = proc.info.get("memory_info")
                    if mem_info:
                        ollama_mb += mem_info.rss / (1024 * 1024)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        vm = psutil.virtual_memory()
        return {
            "python_rss_mb": round(py_mb, 2),
            "ollama_rss_mb": round(ollama_mb, 2),
            "combined_app_ollama_mb": round(py_mb + ollama_mb, 2),
            "system_used_mb": round(vm.used / (1024 * 1024), 2),
            "system_total_mb": round(vm.total / (1024 * 1024), 2),
        }

    def save_uploaded_bytes(self, data: bytes, filename: str) -> Path:
        """Validate uploaded PDF bytes, check duplicates, and persist to documents_dir."""
        validate_pdf_bytes(data, filename, max_size_mb=self.config.max_file_size_mb)
        file_hash = compute_sha256(data)
        existing = self.registry.find_by_hash(file_hash)
        if existing:
            raise PDFValidationError(
                f"Duplicate document detected: '{filename}' matches already registered '{existing.filename}' (ID: {existing.doc_id})."
            )
        target_path = self.config.documents_dir / Path(filename).name
        if target_path.exists():
            stem = target_path.stem
            suffix = target_path.suffix
            target_path = self.config.documents_dir / f"{stem}_{file_hash[:6]}{suffix}"
        target_path.write_bytes(data)
        return target_path

    def ingest_pdf(
        self,
        pdf_path: Path,
        chunk_size_tokens: int | None = None,
        chunk_overlap_tokens: int | None = None,
        replace_existing: bool = True,
        progress_callback: Callable[[str, float], None] | None = None,
    ) -> DocumentRecord:
        """Extract, chunk, embed, and index a PDF into ChromaDB."""
        c_size = chunk_size_tokens or self.config.chunk_size_tokens
        c_overlap = chunk_overlap_tokens if chunk_overlap_tokens is not None else self.config.chunk_overlap_tokens

        if progress_callback:
            progress_callback("Validating and extracting PDF pages...", 0.15)

        extraction: DocumentExtractionResult = extract_pdf_pages(
            pdf_path, max_size_mb=self.config.max_file_size_mb
        )

        # Cache page text for citation verification
        for p in extraction.pages:
            self._page_cache[(extraction.doc_id, p.page_number)] = p.text

        if progress_callback:
            progress_callback(f"Chunking {extraction.non_empty_pages} pages...", 0.35)

        chunks = chunk_document_pages(
            pages=extraction.pages,
            doc_id=extraction.doc_id,
            filename=extraction.filename,
            chunk_size_tokens=c_size,
            chunk_overlap_tokens=c_overlap,
        )
        if not chunks:
            raise PDFValidationError(f"No text chunks could be created from '{extraction.filename}'.")

        if progress_callback:
            progress_callback(f"Generating local embeddings for {len(chunks)} chunks...", 0.60)

        vectors = self.embedder.embed_texts([c.text for c in chunks], batch_size=8)

        if progress_callback:
            progress_callback("Storing vectors in local ChromaDB...", 0.85)

        inserted = self.vector_store.upsert_chunks(
            chunks=chunks,
            embeddings=vectors,
            replace_existing=replace_existing,
        )

        record = DocumentRecord(
            doc_id=extraction.doc_id,
            filename=extraction.filename,
            file_path=extraction.file_path,
            file_hash=extraction.file_hash,
            file_size_bytes=extraction.file_size_bytes,
            page_count=extraction.page_count,
            non_empty_pages=extraction.non_empty_pages,
            empty_pages=extraction.empty_pages,
            chunk_count=inserted,
            chunk_size_tokens=c_size,
            chunk_overlap_tokens=c_overlap,
            status="indexed",
            pdf_title=extraction.pdf_title,
            indexed_at=datetime.now(timezone.utc).isoformat(),
        )
        self.registry.upsert(record)
        self.activity.log(
            "Document Indexed",
            f"{record.filename} ({record.page_count} pages, {record.chunk_count} chunks)",
        )

        if progress_callback:
            progress_callback("Indexing complete.", 1.0)
        return record

    def reindex_document(self, doc_id: str, chunk_size_tokens: int | None = None, chunk_overlap_tokens: int | None = None) -> DocumentRecord:
        """Re-index an existing registered document."""
        record = self.registry.get_document(doc_id)
        if not record:
            raise ValueError(f"Document '{doc_id}' not found in registry.")
        return self.ingest_pdf(
            Path(record.file_path),
            chunk_size_tokens=chunk_size_tokens,
            chunk_overlap_tokens=chunk_overlap_tokens,
            replace_existing=True,
        )

    def delete_document(self, doc_id: str, remove_file: bool = False) -> None:
        """Delete document vectors from ChromaDB and remove from registry."""
        record = self.registry.get_document(doc_id)
        self.vector_store.delete_document(doc_id)
        self.registry.delete(doc_id)
        # Clear page cache entries for this doc
        for key in [k for k in self._page_cache if k[0] == doc_id]:
            del self._page_cache[key]
        if remove_file and record:
            p = Path(record.file_path)
            if p.exists() and self.config.documents_dir in p.parents:
                p.unlink(missing_ok=True)
        if record:
            self.activity.log("Document Deleted", f"{record.filename} (ID: {doc_id})")

    def _ensure_page_cache(self, doc_ids: set[str]) -> None:
        """Lazy-load page texts from PDFs if not yet in memory (for citation verification)."""
        for d_id in doc_ids:
            if any(k[0] == d_id for k in self._page_cache):
                continue
            record = self.registry.get_document(d_id)
            if record and Path(record.file_path).exists():
                try:
                    ext = extract_pdf_pages(Path(record.file_path))
                    for p in ext.pages:
                        self._page_cache[(d_id, p.page_number)] = p.text
                except Exception as exc:
                    logger.warning("Could not load page cache for %s: %s", d_id, exc)

    def answer_question(
        self,
        question: str,
        doc_id: str | None = None,
        chat_history: list[dict[str, str]] | None = None,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
    ) -> QueryResponse:
        """Retrieve relevant passages, generate grounded answer, and verify citations."""
        t_start = time.perf_counter()

        if self.vector_store.count_chunks(doc_id=doc_id) == 0:
            empty_ret = RetrievalOutput(
                query=question,
                all_candidates=[],
                relevant_chunks=[],
                max_similarity=0.0,
                has_sufficient_evidence=False,
            )
            empty_cit = build_and_verify_citations("", [], None)
            return QueryResponse(
                question=question,
                answer="No indexed documents are available. Please upload and index a PDF in the Document Library first.",
                refused=True,
                citations=[],
                citation_report=empty_cit,
                retrieval=empty_ret,
                response_time_seconds=time.perf_counter() - t_start,
                generation_time_seconds=0.0,
                memory_mb=self.current_memory_mb(),
            )

        retrieval = self.retriever.retrieve(
            query=question,
            doc_id=doc_id,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
        )

        if not retrieval.has_sufficient_evidence:
            empty_cit = build_and_verify_citations(REFUSAL_MESSAGE, [], None)
            return QueryResponse(
                question=question,
                answer=f"{REFUSAL_MESSAGE} (Highest passage similarity: {retrieval.max_similarity:.2f}, below threshold {similarity_threshold or self.config.similarity_threshold:.2f}.)",
                refused=True,
                citations=[],
                citation_report=empty_cit,
                retrieval=retrieval,
                response_time_seconds=time.perf_counter() - t_start,
                generation_time_seconds=0.0,
                memory_mb=self.current_memory_mb(),
            )

        # Build context block with explicit document + page headers
        context_parts: list[str] = []
        for idx, chunk in enumerate(retrieval.relevant_chunks, start=1):
            context_parts.append(
                f"[Passage {idx} | File: {chunk.filename} | Page {chunk.page_number} | Similarity: {chunk.similarity:.3f}]\n"
                f"{chunk.text}"
            )
        context_block = "\n\n---\n\n".join(context_parts)

        llm_resp = self.llm.generate_grounded_answer(
            question=question,
            context_block=context_block,
            chat_history=chat_history,
        )

        doc_ids = {c.doc_id for c in retrieval.relevant_chunks}
        self._ensure_page_cache(doc_ids)
        citation_report = build_and_verify_citations(
            answer_text=llm_resp.answer,
            relevant_chunks=retrieval.relevant_chunks,
            page_text_lookup=self._page_cache,
        )

        # Detect explicit refusal phrasing from the LLM
        lower_ans = llm_resp.answer.lower()
        llm_refused = any(
            phrase in lower_ans
            for phrase in (
                "could not be found in the supplied document",
                "not found in the supplied document",
                "not mentioned in the provided",
                "insufficient evidence",
                "does not contain information",
            )
        )

        self.activity.log(
            "Question Answered",
            f"'{question[:60]}...' ({len(citation_report.citations)} citations, {llm_resp.generation_time_seconds:.1f}s)",
        )

        return QueryResponse(
            question=question,
            answer=llm_resp.answer,
            refused=llm_refused,
            citations=citation_report.citations,
            citation_report=citation_report,
            retrieval=retrieval,
            response_time_seconds=time.perf_counter() - t_start,
            generation_time_seconds=llm_resp.generation_time_seconds,
            memory_mb=self.current_memory_mb(),
        )
