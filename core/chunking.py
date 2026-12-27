"""Sentence- and heading-aware configurable chunking with page preservation."""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.pdf_processor import PageContent


@dataclass
class TextChunk:
    """A single chunk ready for embedding and vector storage."""

    chunk_id: str
    doc_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str
    token_estimate: int
    char_count: int


def estimate_tokens(text: str) -> int:
    """Estimate token count consistently (~1.3 tokens per whitespace-delimited word)."""
    if not text:
        return 0
    words = len(text.split())
    return max(1, int(round(words * 1.3)))


def _split_into_units(page_text: str) -> list[str]:
    """Split page text into paragraphs and sentences without breaking headings."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page_text) if p.strip()]
    units: list[str] = []
    for para in paragraphs:
        # Keep short headings or compact table rows intact
        if estimate_tokens(para) <= 80:
            units.append(para)
            continue
        # Otherwise split into sentences
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(])", para)
        for sent in sentences:
            sent = sent.strip()
            if not sent:
                continue
            if estimate_tokens(sent) <= 250:
                units.append(sent)
            else:
                # Fallback split for very long run-on blocks (e.g. dense tables)
                words = sent.split()
                step = 150
                for i in range(0, len(words), step):
                    units.append(" ".join(words[i : i + step]))
    return units


def chunk_page_text(
    page_text: str,
    doc_id: str,
    filename: str,
    page_number: int,
    chunk_size_tokens: int = 500,
    chunk_overlap_tokens: int = 100,
) -> list[TextChunk]:
    """Chunk a single page's text while preserving its original 1-based page number."""
    if chunk_size_tokens <= 0:
        raise ValueError("chunk_size_tokens must be positive.")
    if chunk_overlap_tokens < 0 or chunk_overlap_tokens >= chunk_size_tokens:
        raise ValueError("chunk_overlap_tokens must be >= 0 and < chunk_size_tokens.")

    cleaned = page_text.strip()
    if not cleaned:
        return []

    units = _split_into_units(cleaned)
    if not units:
        return []

    chunks: list[TextChunk] = []
    current_units: list[str] = []
    current_tokens = 0
    chunk_idx = 0

    for unit in units:
        unit_tokens = estimate_tokens(unit)
        if current_units and (current_tokens + unit_tokens > chunk_size_tokens):
            chunk_text = "\n\n".join(current_units).strip()
            chunks.append(
                TextChunk(
                    chunk_id=f"{doc_id}_p{page_number}_c{chunk_idx}",
                    doc_id=doc_id,
                    filename=filename,
                    page_number=page_number,
                    chunk_index=chunk_idx,
                    text=chunk_text,
                    token_estimate=estimate_tokens(chunk_text),
                    char_count=len(chunk_text),
                )
            )
            chunk_idx += 1

            # Build overlap tail from trailing units
            overlap_units: list[str] = []
            overlap_toks = 0
            for prev_unit in reversed(current_units):
                prev_toks = estimate_tokens(prev_unit)
                if overlap_toks + prev_toks > chunk_overlap_tokens and overlap_units:
                    break
                overlap_units.insert(0, prev_unit)
                overlap_toks += prev_toks
                if overlap_toks >= chunk_overlap_tokens:
                    break

            current_units = overlap_units
            current_tokens = sum(estimate_tokens(u) for u in current_units)

        current_units.append(unit)
        current_tokens += unit_tokens

    if current_units:
        chunk_text = "\n\n".join(current_units).strip()
        chunks.append(
            TextChunk(
                chunk_id=f"{doc_id}_p{page_number}_c{chunk_idx}",
                doc_id=doc_id,
                filename=filename,
                page_number=page_number,
                chunk_index=chunk_idx,
                text=chunk_text,
                token_estimate=estimate_tokens(chunk_text),
                char_count=len(chunk_text),
            )
        )

    return chunks


def chunk_document_pages(
    pages: list[PageContent],
    doc_id: str,
    filename: str,
    chunk_size_tokens: int = 500,
    chunk_overlap_tokens: int = 100,
) -> list[TextChunk]:
    """Chunk all non-empty pages of a document while strictly preserving page numbers."""
    all_chunks: list[TextChunk] = []
    for page in pages:
        if page.is_empty or not page.text.strip():
            continue
        page_chunks = chunk_page_text(
            page_text=page.text,
            doc_id=doc_id,
            filename=filename,
            page_number=page.page_number,
            chunk_size_tokens=chunk_size_tokens,
            chunk_overlap_tokens=chunk_overlap_tokens,
        )
        all_chunks.extend(page_chunks)
    return all_chunks
