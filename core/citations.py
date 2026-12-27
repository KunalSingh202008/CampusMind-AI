"""Citation generation and programmatic verification against retrieved chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.vector_store import RetrievedChunk


@dataclass
class VerifiedCitation:
    """A verified source citation backed by retrieved chunk metadata."""

    doc_id: str
    filename: str
    page_number: int
    chunk_id: str
    similarity: float
    passage: str
    verified_in_page_text: bool


@dataclass
class CitationVerificationReport:
    """Audit result comparing cited page numbers in an answer to retrieved chunks."""

    citations: list[VerifiedCitation]
    claimed_pages: list[int]
    retrieved_pages: list[int]
    unverified_claimed_pages: list[int]
    is_citation_valid: bool


def extract_page_references(answer_text: str) -> list[int]:
    """Extract cited page numbers (e.g. [Page 12], Page 12, p. 12) from model output."""
    if not answer_text:
        return []
    matches = re.findall(r"(?:\[?Pages?\s*|p\.\s*)(\d+)", answer_text, flags=re.IGNORECASE)
    seen: list[int] = []
    for m in matches:
        num = int(m)
        if num not in seen:
            seen.append(num)
    return seen


def verify_passage_on_page(passage: str, page_text: str) -> bool:
    """Verify that the retrieved passage actually exists in the extracted page text."""
    if not passage or not page_text:
        return False
    norm_passage = re.sub(r"\s+", " ", passage).strip().lower()
    norm_page = re.sub(r"\s+", " ", page_text).strip().lower()
    if norm_passage in norm_page:
        return True
    # Fallback: check significant prefix/substring match in case of minor whitespace/hyphenation
    snippet = norm_passage[: min(120, len(norm_passage))]
    return snippet in norm_page


def build_and_verify_citations(
    answer_text: str,
    relevant_chunks: list[RetrievedChunk],
    page_text_lookup: dict[tuple[str, int], str] | None = None,
) -> CitationVerificationReport:
    """Build verified citations from retrieved chunks and flag any hallucinated page numbers."""
    retrieved_pages = sorted({c.page_number for c in relevant_chunks})
    claimed_pages = extract_page_references(answer_text)
    unverified = [p for p in claimed_pages if p not in retrieved_pages]

    citations: list[VerifiedCitation] = []
    for chunk in relevant_chunks:
        verified_page = True
        if page_text_lookup is not None:
            raw_page = page_text_lookup.get((chunk.doc_id, chunk.page_number), "")
            verified_page = verify_passage_on_page(chunk.text, raw_page)

        citations.append(
            VerifiedCitation(
                doc_id=chunk.doc_id,
                filename=chunk.filename,
                page_number=chunk.page_number,
                chunk_id=chunk.chunk_id,
                similarity=round(chunk.similarity, 4),
                passage=chunk.text,
                verified_in_page_text=verified_page,
            )
        )

    is_valid = len(unverified) == 0 and all(c.verified_in_page_text for c in citations)
    return CitationVerificationReport(
        citations=citations,
        claimed_pages=claimed_pages,
        retrieved_pages=retrieved_pages,
        unverified_claimed_pages=unverified,
        is_citation_valid=is_valid,
    )
