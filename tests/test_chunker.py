"""Tests for section-aware chunking."""

import pytest

from research_butler.config import ChunkingConfig
from research_butler.models import Section
from research_butler.parsing.chunker import chunk_sections, count_tokens


@pytest.fixture
def chunking_config() -> ChunkingConfig:
    """Standard chunking configuration for tests."""
    return ChunkingConfig(
        algorithm="section_aware_sentence_boundary",
        target_size=800,
        hard_max=1000,
        overlap=120,
    )


@pytest.fixture
def small_config() -> ChunkingConfig:
    """Small chunking config to force splitting in tests."""
    return ChunkingConfig(
        algorithm="section_aware_sentence_boundary",
        target_size=50,
        hard_max=100,
        overlap=10,
    )


class TestCountTokens:
    """Tests for token counting."""

    def test_empty_string(self) -> None:
        """Empty string has zero tokens."""
        assert count_tokens("") == 0

    def test_known_text(self) -> None:
        """Token count for known text is reasonable."""
        tokens = count_tokens("Hello, world!")
        assert 1 <= tokens <= 10


class TestChunkSections:
    """Tests for the chunk_sections function."""

    def test_small_section_single_chunk(self, chunking_config: ChunkingConfig) -> None:
        """A section smaller than target_size becomes one chunk."""
        sections = [
            Section(
                id="sec_1",
                document_id="doc_1",
                title="Introduction",
                level=1,
                order=0,
                text="This is a short introduction. It has only a few sentences.",
            )
        ]

        chunks = chunk_sections(sections, "doc_1", chunking_config)

        assert len(chunks) == 1
        assert chunks[0].document_id == "doc_1"
        assert chunks[0].section_id == "sec_1"
        assert "short introduction" in chunks[0].text

    def test_respects_section_boundaries(self, small_config: ChunkingConfig) -> None:
        """Chunks do not cross section boundaries."""
        sections = [
            Section(
                id="sec_a",
                document_id="doc_1",
                title="Section A",
                level=1,
                order=0,
                text="First section content. " * 20,
            ),
            Section(
                id="sec_b",
                document_id="doc_1",
                title="Section B",
                level=1,
                order=1,
                text="Second section content. " * 20,
            ),
        ]

        chunks = chunk_sections(sections, "doc_1", small_config)

        # All chunks should belong to either sec_a or sec_b
        section_ids = {c.section_id for c in chunks}
        assert section_ids == {"sec_a", "sec_b"}

        # No chunk text should mix content from both sections
        for chunk in chunks:
            if chunk.section_id == "sec_a":
                assert "Second section" not in chunk.text
            elif chunk.section_id == "sec_b":
                assert "First section" not in chunk.text

    def test_large_section_produces_multiple_chunks(self, small_config: ChunkingConfig) -> None:
        """A section larger than target_size is split into multiple chunks."""
        long_text = "This is sentence number one. " * 50
        sections = [
            Section(
                id="sec_long",
                document_id="doc_1",
                title="Long Section",
                level=1,
                order=0,
                text=long_text,
            )
        ]

        chunks = chunk_sections(sections, "doc_1", small_config)

        assert len(chunks) > 1

    def test_empty_section_produces_no_chunks(self, chunking_config: ChunkingConfig) -> None:
        """An empty section produces no chunks."""
        sections = [
            Section(
                id="sec_empty",
                document_id="doc_1",
                title="Empty",
                level=1,
                order=0,
                text="",
            )
        ]

        chunks = chunk_sections(sections, "doc_1", chunking_config)

        assert len(chunks) == 0

    def test_chunk_index_is_global(self, small_config: ChunkingConfig) -> None:
        """Chunk indices are globally sequential across sections."""
        sections = [
            Section(
                id=f"sec_{i}",
                document_id="doc_1",
                title=f"Section {i}",
                level=1,
                order=i,
                text="Some content here. " * 20,
            )
            for i in range(3)
        ]

        chunks = chunk_sections(sections, "doc_1", small_config)

        indices = [c.chunk_index for c in chunks]
        # Indices should be sequential
        assert indices == sorted(indices)

    def test_token_count_within_bounds(self, small_config: ChunkingConfig) -> None:
        """No chunk exceeds hard_max token count."""
        long_text = "Machine learning is a field of study. " * 100
        sections = [
            Section(
                id="sec_ml",
                document_id="doc_1",
                title="ML Section",
                level=1,
                order=0,
                text=long_text,
            )
        ]

        chunks = chunk_sections(sections, "doc_1", small_config)

        for chunk in chunks:
            assert chunk.token_count <= small_config.hard_max
