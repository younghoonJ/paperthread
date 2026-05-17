"""Section detection for parsed document text.

Detects hierarchical section structure from extracted PDF text
using heading patterns common in academic papers.
Propagates page span information from PDF extraction.
"""

from __future__ import annotations

import logging
import re
from uuid import uuid4

from research_butler.ingestion.pdf_loader import PageSpan, resolve_page_for_position
from research_butler.models import Section

logger = logging.getLogger(__name__)

# Patterns for detecting section headings in academic papers
HEADING_PATTERNS: list[tuple[re.Pattern[str], int]] = [
    # Numbered headings: "1. Introduction", "2.1 Method"
    (re.compile(r"^(\d+)\.\s+([A-Z].{2,80})$", re.MULTILINE), 1),
    (re.compile(r"^(\d+\.\d+)\s+([A-Z].{2,80})$", re.MULTILINE), 2),
    (re.compile(r"^(\d+\.\d+\.\d+)\s+([A-Z].{2,80})$", re.MULTILINE), 3),
    # Roman numeral headings: "I. INTRODUCTION", "II. METHOD"
    (re.compile(r"^([IVX]+)\.\s+([A-Z][A-Z\s]{2,80})$", re.MULTILINE), 1),
    # All-caps headings (common in some formats)
    (re.compile(r"^([A-Z][A-Z\s]{4,60})$", re.MULTILINE), 1),
    # "Abstract", "Introduction", "References" standalone
    (
        re.compile(
            r"^(Abstract|Introduction|Related Work|Background|Method|Methods|"
            r"Methodology|Experiments|Results|Discussion|Conclusion|Conclusions|"
            r"References|Acknowledgments|Appendix)$",
            re.MULTILINE | re.IGNORECASE,
        ),
        1,
    ),
]


def detect_sections(
    text: str,
    document_id: str,
    page_spans: list[PageSpan] | None = None,
) -> list[Section]:
    """Detect sections in parsed document text.

    Uses regex patterns to identify heading structures common in
    academic papers. Falls back to a single section if no headings
    are detected. When page_spans is provided, propagates page
    start/end information into each section.

    Parameters:
        text: Full extracted text of the document.
        document_id: ID of the parent document.
        page_spans: Optional page span data from PDF extraction.

    Returns:
        List of Section instances with text content and page ranges populated.
    """
    headings = _find_headings(text)

    if not headings:
        page_start = page_spans[0].page_num if page_spans else None
        page_end = page_spans[-1].page_num if page_spans else None
        return [
            Section(
                id=uuid4().hex[:16],
                document_id=document_id,
                title="Full Document",
                level=1,
                order=0,
                text=text,
                page_start=page_start,
                page_end=page_end,
            )
        ]

    # Sort by position in text
    headings.sort(key=lambda h: h[0])

    sections: list[Section] = []
    for i, (start_pos, title, level) in enumerate(headings):
        if i + 1 < len(headings):
            end_pos = headings[i + 1][0]
        else:
            end_pos = len(text)

        section_text = text[start_pos:end_pos].strip()

        # Resolve page ranges from character positions
        page_start = None
        page_end = None
        if page_spans:
            page_start = resolve_page_for_position(start_pos, page_spans)
            page_end = resolve_page_for_position(max(end_pos - 1, start_pos), page_spans)

        sections.append(
            Section(
                id=uuid4().hex[:16],
                document_id=document_id,
                title=title.strip(),
                level=level,
                order=i,
                text=section_text,
                page_start=page_start,
                page_end=page_end,
            )
        )

    logger.info(f"Detected {len(sections)} sections in document {document_id}")
    return sections


def _find_headings(text: str) -> list[tuple[int, str, int]]:
    """Find all headings in text using pattern matching.

    Returns:
        List of (position, title, level) tuples.
    """
    found: list[tuple[int, str, int]] = []
    seen_positions: set[int] = set()

    for pattern, level in HEADING_PATTERNS:
        for match in pattern.finditer(text):
            pos = match.start()
            # Avoid duplicate headings at the same position
            if pos in seen_positions:
                continue

            # Extract the heading title (last group for numbered headings)
            groups = match.groups()
            title = groups[-1] if len(groups) > 1 else groups[0]

            # Filter out likely false positives
            if _is_likely_heading(title, text, pos):
                found.append((pos, title, level))
                seen_positions.add(pos)

    return found


def _is_likely_heading(title: str, text: str, position: int) -> bool:
    """Filter out false positive headings.

    Parameters:
        title: Candidate heading text.
        text: Full document text.
        position: Position of the heading in text.

    Returns:
        True if the candidate is likely a real heading.
    """
    # Too short or too long
    if len(title.strip()) < 3 or len(title.strip()) > 80:
        return False

    # Likely a sentence fragment (ends with common non-heading punctuation)
    if title.strip().endswith((",", ";", ":")):
        return False

    # Check that it's preceded by a blank line or is at the start
    if position > 0:
        preceding = text[max(0, position - 3) : position]
        if preceding.strip() and "\n" not in preceding:
            return False

    return True
