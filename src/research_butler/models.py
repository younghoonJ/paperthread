"""Data models for Research Butler."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Document:
    """Represents an ingested document."""

    id: str
    source_type: str  # pdf, url, markdown
    title: str
    authors: list[str]
    source_path: str | None
    source_url: str | None
    content_hash: str
    imported_at: datetime
    status: str
    # status values: imported, parsed, sectioned, chunked, indexed,
    # summarized, guided, explained, questioned, self_tested, written, failed
    previous_document_id: str | None = None
    deleted_at: datetime | None = None


@dataclass
class Section:
    """Represents a detected section within a document."""

    id: str
    document_id: str
    title: str
    level: int
    order: int
    text: str
    page_start: int | None = None
    page_end: int | None = None


@dataclass
class Chunk:
    """Represents a text chunk for embedding and retrieval."""

    id: str
    document_id: str
    section_id: str | None
    chunk_index: int
    text: str
    token_count: int
    page_start: int | None = None
    page_end: int | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class ReadingArtifact:
    """Represents a generated reading artifact (summary, guide, etc.)."""

    id: str
    document_id: str
    artifact_type: str
    # types: summary, reading_guide, section_notes, equations,
    # concepts, argument_map, questions, self_test, follow_up
    path: str
    created_at: datetime
    model_name: str
    prompt_version: str


@dataclass
class ReadingQuestion:
    """Represents a question generated during reading analysis."""

    id: str
    document_id: str
    section_id: str | None
    question: str
    question_type: str
    # types: clarification, conceptual, mathematical,
    # critical, connection, implementation, follow_up
    status: str  # open, answered, deferred
    answer: str | None = None


@dataclass
class Concept:
    """Represents an extracted concept from a document."""

    id: str
    name: str
    aliases: list[str]
    description: str
    source_document_ids: list[str]
    related_concepts: list[str]
    confidence: str


@dataclass
class AnnotationOverlay:
    """Represents a PDF annotation overlay."""

    id: str
    document_id: str
    annotation_hash: str
    source_path: str
    imported_at: datetime
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class EvidenceLocator:
    """Points to a specific source location in the document.

    Used to ground claims and artifact content back to source material.

    Attributes:
        document_id: Parent document ID.
        section_id: Section containing the evidence (if resolved).
        section_title: Human-readable section title.
        page_start: Starting page (0-indexed).
        page_end: Ending page (0-indexed).
        chunk_id: Chunk containing the evidence.
        quote_digest: First 80 chars of the source quote for quick verification.
        block_type: Type of content block.
    """

    document_id: str
    section_id: str | None
    section_title: str | None
    page_start: int | None
    page_end: int | None
    chunk_id: str
    quote_digest: str
    block_type: str = "paragraph"
    # block_type values: paragraph, equation, table, figure_caption, reference, unknown


@dataclass
class PaperClaim:
    """A normalized claim extracted from the paper.

    Represents a single factual or argumentative statement found in
    the paper, with its support classification and evidence location.

    Attributes:
        id: Unique claim identifier.
        document_id: Parent document ID.
        claim_text: The normalized claim statement.
        support_mode: How this claim is supported.
        evidence_locator: Where in the paper this claim originates.
        interpretation_status: Whether this is a direct fact, inference, or uncertain.
    """

    id: str
    document_id: str
    claim_text: str
    support_mode: str
    # support_mode values: theoretical, empirical, numerical, simulation,
    # statistical, scientific_inference, hybrid, unsupported
    evidence_locator: EvidenceLocator
    interpretation_status: str
    # interpretation_status values: paper_fact, agent_inference, unresolved


# Status transition order for validation
DOCUMENT_STATUS_ORDER: list[str] = [
    "imported",
    "parsed",
    "sectioned",
    "chunked",
    "indexed",
    "summarized",
    "guided",
    "explained",
    "questioned",
    "self_tested",
    "written",
]

VALID_STATUSES: set[str] = {*DOCUMENT_STATUS_ORDER, "failed"}

ARTIFACT_TYPES: set[str] = {
    "summary",
    "reading_guide",
    "section_notes",
    "equations",
    "concepts",
    "argument_map",
    "questions",
    "self_test",
    "follow_up",
}

QUESTION_TYPES: set[str] = {
    "clarification",
    "conceptual",
    "mathematical",
    "critical",
    "connection",
    "implementation",
    "follow_up",
}
