"""Rule-based quality scoring for generated artifacts.

Evaluates artifact quality without using LLM self-scoring.
Uses deterministic checks: section coverage, groundedness via
source citation coverage, malformed response detection, and
hallucination claim counting via lexical/semantic support.
"""

import logging
import re
from dataclasses import dataclass

from research_butler.config import QualityConfig
from research_butler.storage.vector_store import VectorStore

logger = logging.getLogger(__name__)

# Required markdown headings per artifact type
REQUIRED_SECTIONS: dict[str, list[str]] = {
    "summary": [
        "TL;DR", "Problem", "Main Contribution", "Key Idea",
        "Method Overview", "Evidence", "Limitations",
    ],
    "reading_guide": [
        "Before Reading", "Required background", "Questions to keep in mind",
        "Reading Strategy", "Section-by-section",
    ],
    "section_notes": ["Section", "Role in the paper", "Main content"],
    "concepts": [
        "Core Concepts", "Intuitive explanation", "Technical definition",
        "Role in this paper",
    ],
    "equations": [
        "Equation", "Variables", "Intuition", "How it is used",
    ],
    "argument_map": [
        "Main Claim", "Supporting Claims", "Evidence",
        "Assumptions", "Logical Flow",
    ],
    "questions": [
        "Clarification", "Conceptual", "Critical",
    ],
    "self_test": ["Level 1", "Level 2", "Level 3", "Level 4"],
}

# Pattern for extracting paper-claim statements (English and Korean)
CLAIM_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"the paper (claims|shows|proposes|demonstrates|argues|proves)", re.IGNORECASE),
    re.compile(r"the authors (claim|show|propose|demonstrate|argue|prove)", re.IGNORECASE),
    re.compile(r"according to the paper", re.IGNORECASE),
    re.compile(r"\[Section[:\s]", re.IGNORECASE),
    re.compile(r"\[p\.\s*\d+\]", re.IGNORECASE),
    re.compile(r"\(Section \d+\)", re.IGNORECASE),
    # Korean claim patterns
    re.compile(r"(논문|저자)(은|는|에서|이|가)\s*(주장|제안|제시|증명|보여)"),
    re.compile(r"\[Paper Fact\]"),
    re.compile(r"\[섹션[:\s]"),
    re.compile(r"(본 논문|이 연구)(은|는|에서)"),
]

# Conservative groundedness score when no claims are detected.
# This prevents 0-claim artifacts (e.g. Korean output with only English
# claim patterns) from automatically getting perfect groundedness.
NO_CLAIMS_GROUNDEDNESS = 0.60


@dataclass
class QualityScore:
    """Quality evaluation result for a generated artifact.

    Attributes:
        groundedness_score: Ratio of source-linked claims to total claims.
        section_coverage: Ratio of required sections present.
        malformed_response: Whether the response has structural issues.
        hallucinated_claim_count: Number of unsupported paper-claims.
        overall_score: Composite quality score (0.0 to 1.0).
        publish_decision: 'publish', 'low_confidence', or 'suppressed'.
    """

    groundedness_score: float
    section_coverage: float
    malformed_response: bool
    hallucinated_claim_count: int
    overall_score: float
    publish_decision: str


def evaluate_artifact(
    artifact_text: str,
    artifact_type: str,
    document_id: str,
    vector_store: VectorStore,
    config: QualityConfig,
) -> QualityScore:
    """Evaluate the quality of a generated artifact.

    Uses rule-based checks without LLM self-scoring:
    - Section coverage: checks required markdown headings
    - Groundedness: checks citation/reference presence in claims
    - Malformed response: validates structural integrity
    - Hallucination count: verifies claims against source chunks

    Parameters:
        artifact_text: The generated markdown content.
        artifact_type: Type of artifact (summary, reading_guide, etc.).
        document_id: Source document identifier.
        vector_store: Vector store for semantic verification.
        config: Quality threshold configuration.

    Returns:
        QualityScore with all evaluation metrics.
    """
    section_coverage = _check_section_coverage(artifact_text, artifact_type)
    malformed = _check_malformed(artifact_text, artifact_type)
    groundedness, hallucinated_count = _check_groundedness(
        artifact_text, document_id, vector_store, config
    )

    # Composite score: weighted average
    overall = (
        groundedness * 0.4
        + section_coverage * 0.4
        + (0.0 if malformed else 0.2)
    )

    # Determine publish decision
    # Key artifacts (summary, section_notes, argument_map) that contain no
    # detectable claim markers cannot be published — they lack traceability.
    no_claim_detected = (groundedness == NO_CLAIMS_GROUNDEDNESS)
    grounded_artifact_types = {
        "summary", "section_notes", "concepts", "equations", "argument_map",
    }

    if overall >= config.publish_threshold:
        if no_claim_detected and artifact_type in grounded_artifact_types:
            # Force low_confidence: artifact passed structurally but has
            # no verifiable claim markers for evidence tracing.
            decision = "low_confidence"
        else:
            decision = "publish"
    elif overall >= config.low_confidence_threshold:
        decision = "low_confidence"
    else:
        decision = "suppressed"

    score = QualityScore(
        groundedness_score=groundedness,
        section_coverage=section_coverage,
        malformed_response=malformed,
        hallucinated_claim_count=hallucinated_count,
        overall_score=overall,
        publish_decision=decision,
    )

    logger.info(
        f"Quality score for {artifact_type}: overall={overall:.2f}, "
        f"decision={decision}, hallucinated={hallucinated_count}"
    )
    return score


def _check_section_coverage(artifact_text: str, artifact_type: str) -> float:
    """Check what fraction of required sections are present.

    Parameters:
        artifact_text: Generated markdown content.
        artifact_type: Artifact type for section requirements lookup.

    Returns:
        Coverage ratio between 0.0 and 1.0.
    """
    required = REQUIRED_SECTIONS.get(artifact_type, [])
    if not required:
        return 1.0

    found = 0
    text_lower = artifact_text.lower()
    for section in required:
        if section.lower() in text_lower:
            found += 1

    return found / len(required)


def _check_malformed(artifact_text: str, artifact_type: str) -> bool:
    """Check if the artifact has structural issues.

    Parameters:
        artifact_text: Generated markdown content.
        artifact_type: Artifact type.

    Returns:
        True if the response is malformed.
    """
    if not artifact_text.strip():
        return True

    # Must have at least one markdown heading
    if not re.search(r"^#+\s", artifact_text, re.MULTILINE):
        return True

    # Should have reasonable length (at least 200 chars for any artifact)
    if len(artifact_text.strip()) < 200:
        return True

    return False


def _check_groundedness(
    artifact_text: str,
    document_id: str,
    vector_store: VectorStore,
    config: QualityConfig,
) -> tuple[float, int]:
    """Check groundedness of paper-claims in the artifact.

    Extracts paper-claim sentences and verifies each against source chunks
    using citation references and semantic similarity.

    Parameters:
        artifact_text: Generated markdown content.
        document_id: Source document identifier.
        vector_store: Vector store for semantic search.
        config: Quality thresholds.

    Returns:
        Tuple of (groundedness_score, hallucinated_claim_count).
    """
    claims = _extract_paper_claims(artifact_text)

    if not claims:
        # No explicit paper-claims detected. This can happen when:
        # - The artifact is in Korean but claim patterns are limited
        # - The artifact uses indirect phrasing
        # Use a conservative score to prevent automatic full-pass.
        return NO_CLAIMS_GROUNDEDNESS, 0

    supported = 0
    unsupported = 0

    for claim in claims:
        if _verify_claim(claim, document_id, vector_store, config):
            supported += 1
        else:
            unsupported += 1

    groundedness = supported / len(claims) if claims else 1.0
    return groundedness, unsupported


def _extract_paper_claims(artifact_text: str) -> list[str]:
    """Extract sentences that make claims about the paper content.

    Parameters:
        artifact_text: Generated markdown content.

    Returns:
        List of claim sentences.
    """
    sentences = re.split(r"[.!?]\s+", artifact_text)
    claims: list[str] = []

    for sentence in sentences:
        for pattern in CLAIM_PATTERNS:
            if pattern.search(sentence):
                claims.append(sentence.strip())
                break

    return claims


def _verify_claim(
    claim: str,
    document_id: str,
    vector_store: VectorStore,
    config: QualityConfig,
) -> bool:
    """Verify a single claim against source chunks.

    Uses semantic similarity search and keyword overlap.

    Parameters:
        claim: The claim sentence to verify.
        document_id: Source document identifier.
        vector_store: Vector store for search.
        config: Quality thresholds.

    Returns:
        True if the claim is supported by source material.
    """
    results = vector_store.query(
        query_text=claim,
        document_id=document_id,
        top_k=5,
    )

    if not results:
        return False

    # Check if any result has sufficient similarity
    for result in results:
        distance = float(result.get("distance", 1.0))
        # Chroma cosine distance: 0 = identical, 2 = opposite
        similarity = 1.0 - (distance / 2.0)

        if similarity >= config.similarity_threshold:
            # Also check keyword overlap
            source_text = str(result.get("text", ""))
            overlap = _keyword_overlap(claim, source_text)
            if overlap >= config.keyword_overlap_threshold:
                return True

    return False


def _keyword_overlap(claim: str, source: str) -> float:
    """Calculate keyword overlap ratio between claim and source text.

    Parameters:
        claim: Claim text.
        source: Source chunk text.

    Returns:
        Overlap ratio between 0.0 and 1.0.
    """
    claim_words = set(re.findall(r"\w{3,}", claim.lower()))
    source_words = set(re.findall(r"\w{3,}", source.lower()))

    if not claim_words:
        return 0.0

    overlap = claim_words & source_words
    return len(overlap) / len(claim_words)
