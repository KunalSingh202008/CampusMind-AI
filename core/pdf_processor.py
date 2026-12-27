"""PDF validation, page-preserving text extraction, and document registry."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf

logger = logging.getLogger(__name__)


@dataclass
class PageContent:
    """Extracted text for a single 1-based PDF page."""

    page_number: int
    text: str
    char_count: int
    is_empty: bool


@dataclass
class DocumentExtractionResult:
    """Complete result of extracting and validating a PDF document."""

    doc_id: str
    filename: str
    file_path: str
    file_hash: str
    file_size_bytes: int
    page_count: int
    non_empty_pages: int
    empty_pages: list[int]
    pages: list[PageContent]
    pdf_title: str = ""
    pdf_author: str = ""


class PDFValidationError(ValueError):
    """Raised when an uploaded or local PDF fails validation."""


def compute_sha256(data: bytes) -> str:
    """Compute SHA-256 hex digest for duplicate detection."""
    return hashlib.sha256(data).hexdigest()


def clean_page_text(raw_text: str) -> str:
    """Normalize PDF text while preserving paragraph breaks and headings."""
    if not raw_text:
        return ""
    # Remove null bytes and non-printable control chars except newline/tab
    text = raw_text.replace("\x00", "")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    # Normalize Windows/Mac line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Fix hyphenated line-breaks common in PDF columns (e.g. "compu-\nting" -> "computing")
    text = re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", text)
    # Collapse excessive spaces on each line
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Collapse 3+ consecutive blank lines into 2
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def validate_pdf_bytes(data: bytes, filename: str, max_size_mb: int = 100) -> None:
    """Validate PDF filename, size, magic header, and readability."""
    if not filename.lower().endswith(".pdf"):
        raise PDFValidationError(f"Invalid file type for '{filename}'. Only .pdf files are supported.")
    if not data:
        raise PDFValidationError(f"File '{filename}' is empty (0 bytes).")
    max_bytes = max_size_mb * 1024 * 1024
    if len(data) > max_bytes:
        size_mb = len(data) / (1024 * 1024)
        raise PDFValidationError(
            f"File '{filename}' ({size_mb:.1f} MB) exceeds the {max_size_mb} MB limit."
        )
    if not data[:1024].lstrip().startswith(b"%PDF"):
        raise PDFValidationError(f"File '{filename}' does not have a valid PDF header.")


def extract_pdf_pages(file_path: Path, max_size_mb: int = 100) -> DocumentExtractionResult:
    """Extract text page by page from a PDF while preserving 1-based page numbers."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise PDFValidationError(f"PDF file not found: {path}")

    raw_bytes = path.read_bytes()
    validate_pdf_bytes(raw_bytes, path.name, max_size_mb=max_size_mb)
    file_hash = compute_sha256(raw_bytes)
    doc_id = f"doc_{file_hash[:12]}"

    try:
        pdf_doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFValidationError(f"Could not open '{path.name}' as a valid PDF: {exc}") from exc

    try:
        if pdf_doc.is_encrypted:
            raise PDFValidationError(f"PDF '{path.name}' is password-protected/encrypted.")
        page_count = len(pdf_doc)
        if page_count == 0:
            raise PDFValidationError(f"PDF '{path.name}' contains 0 pages.")

        meta = pdf_doc.metadata or {}
        pages: list[PageContent] = []
        empty_pages: list[int] = []

        for idx in range(page_count):
            page_num = idx + 1  # Strict 1-based original PDF page number
            raw_page_text = pdf_doc[idx].get_text("text")
            cleaned = clean_page_text(raw_page_text)
            is_empty = len(cleaned) == 0
            if is_empty:
                empty_pages.append(page_num)
            pages.append(
                PageContent(
                    page_number=page_num,
                    text=cleaned,
                    char_count=len(cleaned),
                    is_empty=is_empty,
                )
            )

        non_empty_pages = page_count - len(empty_pages)
        if non_empty_pages == 0:
            raise PDFValidationError(
                f"PDF '{path.name}' has {page_count} pages, but no extractable text was found (possibly scanned images)."
            )

        return DocumentExtractionResult(
            doc_id=doc_id,
            filename=path.name,
            file_path=str(path.resolve()),
            file_hash=file_hash,
            file_size_bytes=len(raw_bytes),
            page_count=page_count,
            non_empty_pages=non_empty_pages,
            empty_pages=empty_pages,
            pages=pages,
            pdf_title=(meta.get("title") or "").strip(),
            pdf_author=(meta.get("author") or "").strip(),
        )
    finally:
        pdf_doc.close()


@dataclass
class DocumentRecord:
    """Metadata stored in the persistent document registry."""

    doc_id: str
    filename: str
    file_path: str
    file_hash: str
    file_size_bytes: int
    page_count: int
    non_empty_pages: int
    empty_pages: list[int] = field(default_factory=list)
    chunk_count: int = 0
    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 100
    status: str = "extracted"  # extracted | indexed | error
    error_message: str = ""
    pdf_title: str = ""
    uploaded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    indexed_at: str = ""


class DocumentRegistry:
    """JSON-backed metadata registry for uploaded and indexed PDFs."""

    def __init__(self, registry_path: Path) -> None:
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self._records: dict[str, dict[str, Any]] = self._load()

    def _load(self) -> dict[str, dict[str, Any]]:
        if not self.registry_path.exists():
            return {}
        try:
            data = json.loads(self.registry_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception as exc:
            logger.warning("Failed to load document registry (%s); starting empty.", exc)
            return {}

    def _save(self) -> None:
        self.registry_path.write_text(
            json.dumps(self._records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def list_documents(self) -> list[DocumentRecord]:
        """Return all registered documents sorted newest first."""
        records = [DocumentRecord(**item) for item in self._records.values()]
        records.sort(key=lambda r: r.uploaded_at, reverse=True)
        return records

    def get_document(self, doc_id: str) -> DocumentRecord | None:
        """Retrieve a document record by ID."""
        raw = self._records.get(doc_id)
        return DocumentRecord(**raw) if raw else None

    def find_by_hash(self, file_hash: str) -> DocumentRecord | None:
        """Detect duplicate document by SHA-256 hash."""
        for raw in self._records.values():
            if raw.get("file_hash") == file_hash:
                return DocumentRecord(**raw)
        return None

    def upsert(self, record: DocumentRecord) -> None:
        """Insert or update a document record."""
        self._records[record.doc_id] = asdict(record)
        self._save()

    def delete(self, doc_id: str) -> bool:
        """Delete a document record from the registry."""
        if doc_id in self._records:
            del self._records[doc_id]
            self._save()
            return True
        return False
