"""PDF loading and text extraction using PyMuPDF.

Handles PDF ingestion, text extraction, content hashing, and
duplicate detection. Preserves original PDFs in data/raw/.
Preserves page span information via PAGE_MARKER delimiters.
"""

import hashlib
import json
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import fitz  # PyMuPDF

from research_butler.models import Document

logger = logging.getLogger(__name__)

MINIMUM_TEXT_LENGTH = 100  # Characters required to consider PDF as text-extractable
PAGE_MARKER = "\n\n<!--PAGE:{page_num}-->\n\n"


@dataclass
class PageSpan:
    """Represents a page-level text segment with page number.

    Attributes:
        page_num: 0-indexed page number.
        text: Text content of this page.
        char_start: Character offset where this page starts in the full text.
        char_end: Character offset where this page ends in the full text.
    """

    page_num: int
    text: str
    char_start: int
    char_end: int


def compute_content_hash(pdf_path: Path) -> str:
    """Compute SHA-256 hash of PDF file content.

    Parameters:
        pdf_path: Path to the PDF file.

    Returns:
        Hex-encoded SHA-256 hash string.

    Raises:
        FileNotFoundError: If the PDF file does not exist.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    hasher = hashlib.sha256()
    with pdf_path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def extract_pdf_text_with_pages(pdf_path: Path) -> tuple[str, list[PageSpan]]:
    """Extract text content from a PDF file with page span information.

    Each page is separated by a PAGE_MARKER that encodes the page number.
    PageSpan objects record the character offsets for page-level locating.

    Parameters:
        pdf_path: Path to the PDF file.

    Returns:
        Tuple of (full_text, page_spans).

    Raises:
        FileNotFoundError: If the PDF file does not exist.
        ValueError: If the PDF contains insufficient extractable text.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc = fitz.open(str(pdf_path))
    page_spans: list[PageSpan] = []
    full_text_parts: list[str] = []
    current_offset = 0

    for page_idx, page in enumerate(doc):
        page_text = page.get_text()
        marker = PAGE_MARKER.format(page_num=page_idx)

        if page_idx > 0:
            full_text_parts.append(marker)
            current_offset += len(marker)

        char_start = current_offset
        full_text_parts.append(page_text)
        current_offset += len(page_text)

        page_spans.append(PageSpan(
            page_num=page_idx,
            text=page_text,
            char_start=char_start,
            char_end=current_offset,
        ))

    doc.close()
    full_text = "".join(full_text_parts)

    if len(full_text.strip()) < MINIMUM_TEXT_LENGTH:
        raise ValueError(
            f"PDF contains insufficient extractable text ({len(full_text.strip())} chars). "
            "This may be a scanned document. OCR is not supported in MVP v0.1."
        )

    return full_text, page_spans


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract text content from a PDF file (convenience wrapper).

    Parameters:
        pdf_path: Path to the PDF file.

    Returns:
        Extracted text content with page markers.

    Raises:
        FileNotFoundError: If the PDF file does not exist.
        ValueError: If the PDF contains insufficient extractable text.
    """
    full_text, _ = extract_pdf_text_with_pages(pdf_path)
    return full_text


def resolve_page_for_position(position: int, page_spans: list[PageSpan]) -> int | None:
    """Find the page number for a character position in the full text.

    Parameters:
        position: Character offset in the full extracted text.
        page_spans: List of PageSpan objects.

    Returns:
        Page number (0-indexed) or None if not resolvable.
    """
    for span in page_spans:
        if span.char_start <= position < span.char_end:
            return span.page_num
    return None


def extract_pdf_metadata(pdf_path: Path) -> dict[str, str]:
    """Extract metadata from a PDF file.

    Parameters:
        pdf_path: Path to the PDF file.

    Returns:
        Dictionary with title and author fields.
    """
    doc = fitz.open(str(pdf_path))
    metadata = doc.metadata or {}
    doc.close()

    return {
        "title": metadata.get("title", "") or "",
        "author": metadata.get("author", "") or "",
    }


def ingest_pdf(
    pdf_path: Path,
    raw_dir: Path,
    parsed_dir: Path,
) -> tuple[Document, list[PageSpan]]:
    """Ingest a PDF file: copy to raw storage, extract text, create Document.

    Parameters:
        pdf_path: Path to the source PDF file.
        raw_dir: Directory for permanent raw PDF storage.
        parsed_dir: Directory for extracted text storage.

    Returns:
        Tuple of (Document with status 'imported', page_spans list).

    Raises:
        FileNotFoundError: If PDF file does not exist.
        ValueError: If PDF has insufficient extractable text.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    content_hash = compute_content_hash(pdf_path)
    doc_id = uuid4().hex[:16]

    # Copy original to raw storage
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_destination = raw_dir / f"{doc_id}_{pdf_path.name}"
    shutil.copy2(pdf_path, raw_destination)
    logger.info(f"Copied PDF to raw storage: {raw_destination}")

    # Extract text with page spans
    full_text, page_spans = extract_pdf_text_with_pages(pdf_path)

    # Save parsed text
    parsed_dir.mkdir(parents=True, exist_ok=True)
    parsed_path = parsed_dir / f"{doc_id}.txt"
    parsed_path.write_text(full_text, encoding="utf-8")

    # Save page spans metadata
    spans_path = parsed_dir / f"{doc_id}_pages.json"
    spans_data = [
        {"page_num": s.page_num, "char_start": s.char_start, "char_end": s.char_end}
        for s in page_spans
    ]
    spans_path.write_text(json.dumps(spans_data), encoding="utf-8")
    logger.info(f"Saved parsed text and {len(page_spans)} page spans: {parsed_path}")

    # Extract metadata
    meta = extract_pdf_metadata(pdf_path)
    title = meta["title"] or pdf_path.stem.replace("_", " ").replace("-", " ")
    authors = [a.strip() for a in meta["author"].split(",") if a.strip()]

    document = Document(
        id=doc_id,
        source_type="pdf",
        title=title,
        authors=authors,
        source_path=str(raw_destination),
        source_url=None,
        content_hash=content_hash,
        imported_at=datetime.now(),
        status="imported",
    )

    return document, page_spans
