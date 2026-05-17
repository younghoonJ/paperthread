"""Tests for SQLite metadata database."""

from datetime import datetime
from pathlib import Path

import pytest

from research_butler.models import Chunk, Document, Section
from research_butler.storage.metadata_db import MetadataDB


@pytest.fixture
def db(tmp_path: Path) -> MetadataDB:
    """Create a temporary MetadataDB for testing."""
    db_path = tmp_path / "test.sqlite"
    return MetadataDB(db_path, backup_dir=tmp_path / "backups")


@pytest.fixture
def sample_document() -> Document:
    """Create a sample document for testing."""
    return Document(
        id="doc_test_001",
        source_type="pdf",
        title="Test Paper Title",
        authors=["Author One", "Author Two"],
        source_path="/data/raw/test.pdf",
        source_url=None,
        content_hash="abc123def456",
        imported_at=datetime(2026, 1, 15, 10, 30, 0),
        status="imported",
    )


class TestDocumentOperations:
    """Tests for document CRUD operations."""

    def test_insert_and_retrieve_document(self, db: MetadataDB, sample_document: Document) -> None:
        """Inserted document can be retrieved by ID."""
        db.insert_document(sample_document)
        retrieved = db.get_document(sample_document.id)

        assert retrieved is not None
        assert retrieved.id == sample_document.id
        assert retrieved.title == "Test Paper Title"
        assert retrieved.authors == ["Author One", "Author Two"]
        assert retrieved.status == "imported"

    def test_get_document_by_hash(self, db: MetadataDB, sample_document: Document) -> None:
        """Document can be retrieved by content hash."""
        db.insert_document(sample_document)
        retrieved = db.get_document_by_hash("abc123def456")

        assert retrieved is not None
        assert retrieved.id == sample_document.id

    def test_get_nonexistent_document_returns_none(self, db: MetadataDB) -> None:
        """Getting a non-existent document returns None."""
        assert db.get_document("nonexistent") is None

    def test_duplicate_hash_raises(self, db: MetadataDB, sample_document: Document) -> None:
        """Inserting a document with duplicate content_hash raises IntegrityError."""
        import sqlite3
        db.insert_document(sample_document)
        with pytest.raises(sqlite3.IntegrityError):
            db.insert_document(sample_document)

    def test_update_status(self, db: MetadataDB, sample_document: Document) -> None:
        """Document status can be updated."""
        db.insert_document(sample_document)
        db.update_document_status(sample_document.id, "parsed")
        retrieved = db.get_document(sample_document.id)

        assert retrieved is not None
        assert retrieved.status == "parsed"

    def test_soft_delete(self, db: MetadataDB, sample_document: Document) -> None:
        """Soft-deleted documents have deleted_at set and are hidden from default list."""
        db.insert_document(sample_document)
        db.soft_delete_document(sample_document.id)

        # Not in default list
        docs = db.list_documents(include_deleted=False)
        assert len(docs) == 0

        # Still in include_deleted list
        docs = db.list_documents(include_deleted=True)
        assert len(docs) == 1
        assert docs[0].deleted_at is not None

    def test_list_documents_ordered_by_import_date(self, db: MetadataDB) -> None:
        """Documents are listed in reverse chronological order."""
        for i in range(3):
            doc = Document(
                id=f"doc_{i}",
                source_type="pdf",
                title=f"Paper {i}",
                authors=[],
                source_path=None,
                source_url=None,
                content_hash=f"hash_{i}",
                imported_at=datetime(2026, 1, i + 1),
                status="imported",
            )
            db.insert_document(doc)

        docs = db.list_documents()
        assert len(docs) == 3
        assert docs[0].id == "doc_2"  # Most recent first


class TestSectionOperations:
    """Tests for section operations."""

    def test_insert_and_retrieve_sections(self, db: MetadataDB, sample_document: Document) -> None:
        """Sections are inserted and retrieved in order."""
        db.insert_document(sample_document)
        sections = [
            Section(
                id=f"sec_{i}",
                document_id=sample_document.id,
                title=f"Section {i}",
                level=1,
                order=i,
                text=f"Content of section {i}",
            )
            for i in range(3)
        ]
        db.insert_sections(sections)

        retrieved = db.get_sections(sample_document.id)
        assert len(retrieved) == 3
        assert retrieved[0].title == "Section 0"
        assert retrieved[2].title == "Section 2"


class TestChunkOperations:
    """Tests for chunk operations."""

    def test_insert_and_retrieve_chunks(self, db: MetadataDB, sample_document: Document) -> None:
        """Chunks are inserted and retrieved in order."""
        db.insert_document(sample_document)
        chunks = [
            Chunk(
                id=f"chunk_{i}",
                document_id=sample_document.id,
                section_id=None,
                chunk_index=i,
                text=f"Chunk text {i}",
                token_count=50,
                metadata={"block_type": "text"},
            )
            for i in range(5)
        ]
        db.insert_chunks(chunks)

        retrieved = db.get_chunks(sample_document.id)
        assert len(retrieved) == 5
        assert retrieved[0].text == "Chunk text 0"
        assert retrieved[0].metadata == {"block_type": "text"}


class TestIntegrityAndBackup:
    """Tests for database integrity and backup operations."""

    def test_integrity_check_passes_on_healthy_db(self, db: MetadataDB) -> None:
        """Integrity check returns True on a healthy database."""
        assert db.integrity_check() is True

    def test_backup_creates_file(self, db: MetadataDB, tmp_path: Path) -> None:
        """Backup creates a copy of the database."""
        backup_path = db.backup()
        assert backup_path.exists()
        assert backup_path.stat().st_size > 0
