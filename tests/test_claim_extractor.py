"""Tests for claim extraction and evidence grounding."""

from research_butler.models import Chunk, Section
from research_butler.reading.claim_extractor import (
    extract_claims,
    format_claims_for_prompt,
)


def _make_section(text: str, section_id: str = "sec_1") -> Section:
    return Section(
        id=section_id,
        document_id="doc_1",
        title="Method",
        level=1,
        order=0,
        text=text,
        page_start=2,
        page_end=3,
    )


def _make_chunk(text: str, section_id: str = "sec_1", idx: int = 0) -> Chunk:
    return Chunk(
        id=f"chunk_{idx}",
        document_id="doc_1",
        section_id=section_id,
        chunk_index=idx,
        text=text,
        token_count=50,
        page_start=2,
        page_end=3,
        metadata={"block_type": "text"},
    )


class TestExtractClaims:
    """Tests for claim extraction."""

    def test_extracts_unsupported_claim(self) -> None:
        """Sentences with 'we propose' pattern are extracted as unsupported claims."""
        text = "We propose a new method for efficient training. It is fast."
        sections = [_make_section(text)]
        chunks = [_make_chunk(text)]

        claims = extract_claims(sections, chunks, "doc_1")

        assert len(claims) >= 1
        unsupported = [c for c in claims if c.support_mode == "unsupported"]
        assert len(unsupported) >= 1
        assert "propose" in unsupported[0].claim_text.lower()

    def test_extracts_numerical_claim(self) -> None:
        """Sentences referencing tables/benchmarks are classified as numerical."""
        text = "Our results show a 30% improvement over the baseline in Table 1."
        sections = [_make_section(text)]
        chunks = [_make_chunk(text)]

        claims = extract_claims(sections, chunks, "doc_1")

        numerical = [c for c in claims if c.support_mode == "numerical"]
        assert len(numerical) >= 1

    def test_evidence_locator_has_page_info(self) -> None:
        """Extracted claims carry page information from sections."""
        text = "We demonstrate state-of-the-art performance on this benchmark."
        sections = [_make_section(text)]
        chunks = [_make_chunk(text)]

        claims = extract_claims(sections, chunks, "doc_1")

        assert len(claims) >= 1
        locator = claims[0].evidence_locator
        assert locator.page_start == 2
        assert locator.page_end == 3
        assert locator.section_id == "sec_1"

    def test_no_claims_from_plain_text(self) -> None:
        """Plain descriptive text without claim indicators yields no claims."""
        text = "The data was collected over three months from various sources."
        sections = [_make_section(text)]
        chunks = [_make_chunk(text)]

        claims = extract_claims(sections, chunks, "doc_1")

        assert len(claims) == 0

    def test_deterministic_claim_ids(self) -> None:
        """Same input produces same claim IDs."""
        text = "We propose a novel architecture for language modeling."
        sections = [_make_section(text)]
        chunks = [_make_chunk(text)]

        claims_1 = extract_claims(sections, chunks, "doc_1")
        claims_2 = extract_claims(sections, chunks, "doc_1")

        assert claims_1[0].id == claims_2[0].id


class TestFormatClaimsForPrompt:
    """Tests for claim formatting."""

    def test_formats_claims_with_metadata(self) -> None:
        """Formatted output includes support mode and location info."""
        text = "We show that our method outperforms all baselines."
        sections = [_make_section(text)]
        chunks = [_make_chunk(text)]

        claims = extract_claims(sections, chunks, "doc_1")
        formatted = format_claims_for_prompt(claims)

        assert "Support mode:" in formatted
        assert "Section:" in formatted
        assert "Page:" in formatted

    def test_empty_claims_returns_message(self) -> None:
        """No claims returns an informative placeholder."""
        formatted = format_claims_for_prompt([])
        assert "No structured claims" in formatted
