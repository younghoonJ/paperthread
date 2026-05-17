"""Tests for vault writer."""

from datetime import datetime
from pathlib import Path

from research_butler.models import Document
from research_butler.templates.vault_writer import (
    slugify,
    write_paper_vault,
)


def _make_document() -> Document:
    return Document(
        id="doc_test_001",
        source_type="pdf",
        title="Attention Is All You Need",
        authors=["Vaswani", "Shazeer"],
        source_path="/data/raw/attention.pdf",
        source_url=None,
        content_hash="abc123",
        imported_at=datetime(2026, 3, 1, 10, 0),
        status="written",
    )


class TestSlugify:
    """Tests for title slugification."""

    def test_basic_title(self) -> None:
        """Simple title converts to lowercase with hyphens."""
        assert slugify("Attention Is All You Need") == "attention-is-all-you-need"

    def test_special_characters_removed(self) -> None:
        """Special characters are stripped."""
        assert slugify("A (New) Method: v2.0") == "a-new-method-v20"

    def test_long_title_truncated(self) -> None:
        """Titles longer than 80 chars are truncated."""
        long_title = "A" * 100
        assert len(slugify(long_title)) <= 80


class TestWritePaperVault:
    """Tests for vault writing."""

    def test_creates_paper_directory(self, tmp_path: Path) -> None:
        """write_paper_vault creates the paper directory."""
        doc = _make_document()
        artifacts = {"summary": "# Summary\n\nContent here."}

        result = write_paper_vault(doc, artifacts, tmp_path)

        assert result.exists()
        assert result.is_dir()

    def test_writes_index_md(self, tmp_path: Path) -> None:
        """Index file is created with metadata."""
        doc = _make_document()
        artifacts = {"summary": "# Summary\n\nContent."}

        paper_dir = write_paper_vault(doc, artifacts, tmp_path)
        index = paper_dir / "index.md"

        assert index.exists()
        content = index.read_text(encoding="utf-8")
        assert "Attention Is All You Need" in content
        assert "Vaswani" in content

    def test_writes_artifact_with_managed_block(self, tmp_path: Path) -> None:
        """Artifact files contain managed block markers."""
        doc = _make_document()
        artifacts = {"summary": "# Summary\n\nGenerated content."}

        paper_dir = write_paper_vault(doc, artifacts, tmp_path)
        summary = paper_dir / "summary.md"

        assert summary.exists()
        content = summary.read_text(encoding="utf-8")
        assert "rb:managed:start" in content
        assert "rb:managed:end" in content
        assert "Generated content" in content

    def test_preserves_user_notes_in_index(self, tmp_path: Path) -> None:
        """Re-writing vault preserves user notes section in index."""
        doc = _make_document()
        artifacts = {"summary": "# Summary\n\nV1 content."}

        paper_dir = write_paper_vault(doc, artifacts, tmp_path)
        index = paper_dir / "index.md"

        # Simulate user adding notes
        existing = index.read_text(encoding="utf-8")
        modified = existing.replace(
            "## My Notes\n",
            "## My Notes\n\nThis is my personal note about the paper.\n",
        )
        index.write_text(modified, encoding="utf-8")

        # Re-write vault
        artifacts_v2 = {"summary": "# Summary\n\nV2 content."}
        write_paper_vault(doc, artifacts_v2, tmp_path)

        final = index.read_text(encoding="utf-8")
        assert "personal note about the paper" in final

    def test_replaces_managed_block_on_regeneration(self, tmp_path: Path) -> None:
        """Regeneration replaces only the managed block content."""
        doc = _make_document()
        artifacts = {"summary": "# Summary\n\nOriginal."}
        paper_dir = write_paper_vault(doc, artifacts, tmp_path)

        # Regenerate
        artifacts_v2 = {"summary": "# Summary\n\nUpdated."}
        write_paper_vault(doc, artifacts_v2, tmp_path)

        summary = paper_dir / "summary.md"
        content = summary.read_text(encoding="utf-8")
        assert "Updated" in content
        assert "Original" not in content

    def test_skips_empty_artifacts(self, tmp_path: Path) -> None:
        """Empty artifact content does not create a file."""
        doc = _make_document()
        artifacts = {"summary": "", "reading_guide": "# Guide\n\nContent."}

        paper_dir = write_paper_vault(doc, artifacts, tmp_path)

        assert not (paper_dir / "summary.md").exists()
        assert (paper_dir / "reading_guide.md").exists()
