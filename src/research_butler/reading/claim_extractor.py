"""Claim extraction and evidence grounding layer.

Extracts candidate claims from paper sections, attaches evidence locators,
and classifies support mode. This intermediate representation is used by
agents to generate grounded artifacts.
"""

import hashlib
import logging
import re

from research_butler.models import Chunk, EvidenceLocator, PaperClaim, Section

logger = logging.getLogger(__name__)

# English patterns indicating a factual/argumentative claim
CLAIM_INDICATORS_EN: list[re.Pattern[str]] = [
    re.compile(r"we (propose|show|demonstrate|prove|introduce|present|argue)", re.IGNORECASE),
    re.compile(r"(this|our) (method|approach|model|algorithm|framework)", re.IGNORECASE),
    re.compile(r"(outperforms|achieves|improves|reduces|surpasses)", re.IGNORECASE),
    re.compile(r"(results? show|experiments? (show|demonstrate|confirm))", re.IGNORECASE),
    re.compile(r"(theorem|lemma|proposition|corollary)\s+\d+", re.IGNORECASE),
    re.compile(r"(assumption|hypothesis|conjecture)\s+\d*", re.IGNORECASE),
    re.compile(
        r"(significant|substantial|notable|remarkable)\s+(improvement|gain|reduction)",
        re.IGNORECASE,
    ),
    re.compile(r"(state-of-the-art|SOTA|baseline)", re.IGNORECASE),
]

# Korean patterns indicating a factual/argumentative claim
CLAIM_INDICATORS_KO: list[re.Pattern[str]] = [
    re.compile(r"(제안|제시|증명|보여|입증)(한다|하였다|했다|함)"),
    re.compile(r"(본 (논문|연구|방법|모델|알고리즘))"),
    re.compile(r"(성능이|정확도가|효율이).*(향상|개선|증가|감소)"),
    re.compile(r"(실험 결과|결과는|실험에서)"),
    re.compile(r"(정리|보조정리|따름정리|정의)\s*\d+"),
    re.compile(r"(가정|가설)(한다|하에|하면)"),
    re.compile(r"(우수한|뛰어난|유의미한|현저한)\s*(성능|결과|개선)"),
    re.compile(r"(기존|종래|선행)\s*(방법|연구|모델)"),
    re.compile(r"(능가|초과|달성)(한다|하였다|했다|함)"),
]

# Combined claim indicators (both languages)
CLAIM_INDICATORS: list[re.Pattern[str]] = CLAIM_INDICATORS_EN + CLAIM_INDICATORS_KO

# Patterns for equations/formal objects
EQUATION_INDICATORS: list[re.Pattern[str]] = [
    re.compile(r"\$.*?\$"),
    re.compile(r"\\begin\{(equation|align|gather)\}"),
    re.compile(r"(Definition|Theorem|Lemma|Proposition)\s+\d+", re.IGNORECASE),
    re.compile(r"(정리|정의|보조정리)\s*\d+"),
]

# Sentence splitter (handles both English and Korean sentence endings)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?。])\s+(?=[A-Z\[가-힣])")


def extract_claims(
    sections: list[Section],
    chunks: list[Chunk],
    document_id: str,
) -> list[PaperClaim]:
    """Extract candidate claims from paper sections with evidence locators.

    Scans each section for sentences that contain claim indicators,
    links them to the nearest chunk for evidence locating, and classifies
    the support mode based on textual patterns.

    Parameters:
        sections: List of detected sections.
        chunks: List of indexed chunks.
        document_id: Parent document ID.

    Returns:
        List of PaperClaim instances with evidence locators.
    """
    claims: list[PaperClaim] = []
    chunk_lookup = _build_chunk_lookup(chunks)

    for section in sections:
        sentences = SENTENCE_SPLIT.split(section.text)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:
                continue

            support_mode = _classify_support_mode(sentence)
            if support_mode is None:
                continue

            # Find best matching chunk for this sentence
            chunk_id = _find_nearest_chunk(sentence, section.id, chunk_lookup)
            block_type = _detect_block_type(sentence)

            locator = EvidenceLocator(
                document_id=document_id,
                section_id=section.id,
                section_title=section.title,
                page_start=section.page_start,
                page_end=section.page_end,
                chunk_id=chunk_id or "",
                quote_digest=sentence[:80],
                block_type=block_type,
            )

            claim_id = _make_claim_id(document_id, section.id, sentence)
            interpretation = _classify_interpretation(sentence, support_mode)

            claims.append(PaperClaim(
                id=claim_id,
                document_id=document_id,
                claim_text=sentence,
                support_mode=support_mode,
                evidence_locator=locator,
                interpretation_status=interpretation,
            ))

    logger.info(f"Extracted {len(claims)} claims from {len(sections)} sections")
    return claims


def _classify_support_mode(sentence: str) -> str | None:
    """Classify the support mode of a sentence per paper-reading contract.

    Contract-defined support modes:
    - theoretical: formal proof, theorem, lemma
    - empirical: experiments, measurements, observations
    - numerical: computational results, benchmarks, tables/figures
    - simulation: simulation-based evidence
    - statistical: statistical tests, significance, p-values
    - scientific_inference: inferred from stated facts
    - hybrid: multiple evidence types combined
    - unsupported: claimed without evidence

    Parameters:
        sentence: A sentence from the paper.

    Returns:
        Support mode string or None if not recognized as a claim.
    """
    sentence_lower = sentence.lower()

    # theoretical: formal proofs, theorems, lemmas
    if re.search(
        r"(theorem|lemma|proof|proposition|corollary|정리|보조정리|증명)",
        sentence_lower,
    ):
        return "theoretical"

    # statistical: significance, p-values, confidence intervals
    if re.search(
        r"(p-value|p\s*<|significance|confidence interval|통계적|유의)",
        sentence_lower,
    ):
        return "statistical"

    # simulation: simulation-based evidence
    if re.search(r"(simulat|시뮬레이션)", sentence_lower):
        return "simulation"

    # empirical: experiments, real-world observations
    if re.search(
        r"(experiment|evaluation|실험|평가|관측|observation)",
        sentence_lower,
    ):
        return "empirical"

    # numerical: tables, figures, benchmarks, computational results
    if re.search(
        r"(table \d|figure \d|benchmark|accuracy|표 \d|그림 \d|정확도)",
        sentence_lower,
    ):
        return "numerical"

    # scientific_inference: citations, inferred from prior work
    if re.search(r"\[\d+\]|\([A-Z][a-z]+.*?\d{4}\)", sentence):
        return "scientific_inference"

    # Check if it matches any claim indicator pattern
    for pattern in CLAIM_INDICATORS:
        if pattern.search(sentence):
            return "unsupported"

    # Korean assumption patterns
    if re.search(
        r"(we assume|assumption|given that|suppose|가정|전제)",
        sentence_lower,
    ):
        return "unsupported"

    return None


def _classify_interpretation(sentence: str, support_mode: str) -> str:
    """Classify whether a claim is a paper fact, agent inference, or unresolved.

    Parameters:
        sentence: The claim sentence.
        support_mode: Already classified support mode.

    Returns:
        Interpretation status string.
    """
    # Claims with direct evidence are paper facts
    supported_modes = {
        "theoretical", "empirical", "numerical",
        "simulation", "statistical", "hybrid",
    }
    if support_mode in supported_modes:
        return "paper_fact"

    # Scientific inference from citations
    if support_mode == "scientific_inference":
        return "paper_fact"

    # Unsupported claims need further verification
    if support_mode == "unsupported":
        return "unresolved"

    return "unresolved"


def _detect_block_type(sentence: str) -> str:
    """Detect the block type of a sentence.

    Parameters:
        sentence: Text to classify.

    Returns:
        Block type string.
    """
    for pattern in EQUATION_INDICATORS:
        if pattern.search(sentence):
            return "equation"

    if re.search(r"(Table|Tab\.)\s+\d+", sentence):
        return "table"

    if re.search(r"(Figure|Fig\.)\s+\d+", sentence):
        return "figure_caption"

    if re.search(r"^\[\d+\]", sentence):
        return "reference"

    return "paragraph"


def _build_chunk_lookup(chunks: list[Chunk]) -> dict[str, list[Chunk]]:
    """Build a section_id -> chunks mapping for fast lookup.

    Parameters:
        chunks: All chunks for the document.

    Returns:
        Dictionary mapping section_id to list of chunks.
    """
    lookup: dict[str, list[Chunk]] = {}
    for chunk in chunks:
        key = chunk.section_id or ""
        if key not in lookup:
            lookup[key] = []
        lookup[key].append(chunk)
    return lookup


def _find_nearest_chunk(
    sentence: str,
    section_id: str,
    chunk_lookup: dict[str, list[Chunk]],
) -> str | None:
    """Find the chunk that best contains the given sentence.

    Uses simple substring matching within the section's chunks.

    Parameters:
        sentence: Sentence to locate.
        section_id: Section containing the sentence.
        chunk_lookup: Section-to-chunks mapping.

    Returns:
        Chunk ID or None if not found.
    """
    section_chunks = chunk_lookup.get(section_id, [])

    # Try exact substring match first
    for chunk in section_chunks:
        if sentence[:40] in chunk.text:
            return chunk.id

    # Fallback: return first chunk in section
    if section_chunks:
        return section_chunks[0].id

    return None


def _make_claim_id(document_id: str, section_id: str, claim_text: str) -> str:
    """Generate a deterministic claim ID.

    Parameters:
        document_id: Parent document ID.
        section_id: Section containing the claim.
        claim_text: The claim text.

    Returns:
        Deterministic claim ID.
    """
    raw = f"{document_id}:{section_id}:{claim_text[:100]}"
    digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return f"claim_{digest}"


def format_claims_for_prompt(claims: list[PaperClaim]) -> str:
    """Format extracted claims into a structured text block for agent prompts.

    Each claim is rendered with its support mode, evidence location,
    and interpretation status so agents can produce grounded artifacts.

    Parameters:
        claims: List of extracted PaperClaim instances.

    Returns:
        Formatted claims text for inclusion in agent prompts.
    """
    if not claims:
        return "(No structured claims extracted)"

    lines: list[str] = []
    lines.append("## Extracted Claims (grounded to source)\n")

    for i, claim in enumerate(claims, 1):
        loc = claim.evidence_locator
        lines.append(f"### Claim {i}")
        lines.append(f"- Text: {claim.claim_text}")
        lines.append(f"- Support mode: {claim.support_mode}")
        lines.append(f"- Interpretation: {claim.interpretation_status}")
        lines.append(f"- Section: {loc.section_title or 'unknown'}")
        lines.append(f"- Page: {loc.page_start}–{loc.page_end}")
        lines.append(f"- Block type: {loc.block_type}")
        lines.append(f"- Chunk: {loc.chunk_id}")
        lines.append("")

    return "\n".join(lines)
