"""SQLite metadata database for Research Butler.

Manages document metadata, sections, chunks, artifacts, and questions.
Uses WAL mode for concurrent read safety. Performs integrity checks
before and after destructive operations.
"""

import json
import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from research_butler.models import (
    AnnotationOverlay,
    Chunk,
    Document,
    ReadingArtifact,
    ReadingQuestion,
    Section,
)

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    title TEXT,
    authors_json TEXT,
    source_path TEXT,
    source_url TEXT,
    content_hash TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    previous_document_id TEXT,
    deleted_at TEXT
);

CREATE TABLE IF NOT EXISTS sections (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    title TEXT NOT NULL,
    level INTEGER NOT NULL,
    section_order INTEGER NOT NULL,
    text TEXT NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    section_id TEXT,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    token_count INTEGER,
    page_start INTEGER,
    page_end INTEGER,
    metadata_json TEXT,
    FOREIGN KEY(document_id) REFERENCES documents(id),
    FOREIGN KEY(section_id) REFERENCES sections(id)
);

CREATE TABLE IF NOT EXISTS artifacts (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    artifact_type TEXT NOT NULL,
    path TEXT NOT NULL,
    model_name TEXT,
    prompt_version TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS annotation_overlays (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    annotation_hash TEXT NOT NULL,
    source_path TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    metadata_json TEXT,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS reading_questions (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    section_id TEXT,
    question TEXT NOT NULL,
    question_type TEXT NOT NULL,
    status TEXT NOT NULL,
    answer TEXT,
    FOREIGN KEY(document_id) REFERENCES documents(id),
    FOREIGN KEY(section_id) REFERENCES sections(id)
);

CREATE TABLE IF NOT EXISTS concepts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    aliases_json TEXT,
    description TEXT,
    related_concepts_json TEXT,
    confidence TEXT
);

CREATE TABLE IF NOT EXISTS document_concepts (
    document_id TEXT NOT NULL,
    concept_id TEXT NOT NULL,
    relevance_score REAL,
    PRIMARY KEY(document_id, concept_id)
);
"""


class MetadataDB:
    """SQLite metadata database manager.

    Parameters:
        db_path: Path to the SQLite database file.
        backup_dir: Path to the backup directory.
    """

    def __init__(self, db_path: Path, backup_dir: Path | None = None) -> None:
        self._db_path = db_path
        self._backup_dir = backup_dir or db_path.parent / "backups"
        self._backup_dir.mkdir(parents=True, exist_ok=True)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path))
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.row_factory = sqlite3.Row
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        """Create tables if they do not exist."""
        self._conn.executescript(SCHEMA_SQL)
        self._conn.commit()

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()

    def backup(self) -> Path:
        """Create a timestamped backup of the database.

        Returns:
            Path to the backup file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self._backup_dir / f"metadata_{timestamp}.sqlite"
        shutil.copy2(self._db_path, backup_path)
        logger.info(f"Database backed up to {backup_path}")
        return backup_path

    def integrity_check(self) -> bool:
        """Run PRAGMA integrity_check on the database.

        Returns:
            True if integrity check passes.

        Raises:
            RuntimeError: If integrity check fails.
        """
        result = self._conn.execute("PRAGMA integrity_check").fetchone()
        if result[0] != "ok":
            raise RuntimeError(f"Database integrity check failed: {result[0]}")
        return True

    # --- Document operations ---

    def insert_document(self, doc: Document) -> None:
        """Insert a new document record.

        Parameters:
            doc: Document instance to insert.

        Raises:
            sqlite3.IntegrityError: If content_hash already exists.
        """
        self._conn.execute(
            """INSERT INTO documents
            (id, source_type, title, authors_json, source_path, source_url,
             content_hash, status, imported_at, previous_document_id, deleted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                doc.id,
                doc.source_type,
                doc.title,
                json.dumps(doc.authors),
                doc.source_path,
                doc.source_url,
                doc.content_hash,
                doc.status,
                doc.imported_at.isoformat(),
                doc.previous_document_id,
                doc.deleted_at.isoformat() if doc.deleted_at else None,
            ),
        )
        self._conn.commit()

    def get_document(self, doc_id: str) -> Document | None:
        """Retrieve a document by ID.

        Parameters:
            doc_id: Document identifier.

        Returns:
            Document instance or None if not found.
        """
        row = self._conn.execute(
            "SELECT * FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
        if row is None:
            return None
        return self._row_to_document(row)

    def get_document_by_hash(self, content_hash: str) -> Document | None:
        """Retrieve a document by content hash.

        Parameters:
            content_hash: SHA-256 hash of document content.

        Returns:
            Document instance or None if not found.
        """
        row = self._conn.execute(
            "SELECT * FROM documents WHERE content_hash = ?", (content_hash,)
        ).fetchone()
        if row is None:
            return None
        return self._row_to_document(row)

    def update_document_status(self, doc_id: str, status: str) -> None:
        """Update document processing status.

        Parameters:
            doc_id: Document identifier.
            status: New status value.
        """
        self._conn.execute(
            "UPDATE documents SET status = ? WHERE id = ?", (status, doc_id)
        )
        self._conn.commit()

    def soft_delete_document(self, doc_id: str) -> None:
        """Mark a document as soft-deleted.

        Parameters:
            doc_id: Document identifier.
        """
        now = datetime.now().isoformat()
        self._conn.execute(
            "UPDATE documents SET deleted_at = ? WHERE id = ?", (now, doc_id)
        )
        self._conn.commit()

    def list_documents(self, include_deleted: bool = False) -> list[Document]:
        """List all documents.

        Parameters:
            include_deleted: Whether to include soft-deleted documents.

        Returns:
            List of Document instances.
        """
        if include_deleted:
            rows = self._conn.execute(
                "SELECT * FROM documents ORDER BY imported_at DESC"
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM documents WHERE deleted_at IS NULL ORDER BY imported_at DESC"
            ).fetchall()
        return [self._row_to_document(row) for row in rows]

    def _row_to_document(self, row: sqlite3.Row) -> Document:
        """Convert a database row to a Document instance."""
        return Document(
            id=row["id"],
            source_type=row["source_type"],
            title=row["title"] or "",
            authors=json.loads(row["authors_json"]) if row["authors_json"] else [],
            source_path=row["source_path"],
            source_url=row["source_url"],
            content_hash=row["content_hash"],
            imported_at=datetime.fromisoformat(row["imported_at"]),
            status=row["status"],
            previous_document_id=row["previous_document_id"],
            deleted_at=datetime.fromisoformat(row["deleted_at"]) if row["deleted_at"] else None,
        )

    # --- Section operations ---

    def insert_sections(self, sections: list[Section]) -> None:
        """Insert multiple sections.

        Parameters:
            sections: List of Section instances.
        """
        self._conn.executemany(
            """INSERT INTO sections
            (id, document_id, title, level, section_order, text, page_start, page_end)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (s.id, s.document_id, s.title, s.level, s.order, s.text, s.page_start, s.page_end)
                for s in sections
            ],
        )
        self._conn.commit()

    def get_sections(self, document_id: str) -> list[Section]:
        """Retrieve all sections for a document.

        Parameters:
            document_id: Document identifier.

        Returns:
            List of Section instances ordered by section_order.
        """
        rows = self._conn.execute(
            "SELECT * FROM sections WHERE document_id = ? ORDER BY section_order",
            (document_id,),
        ).fetchall()
        return [
            Section(
                id=row["id"],
                document_id=row["document_id"],
                title=row["title"],
                level=row["level"],
                order=row["section_order"],
                text=row["text"],
                page_start=row["page_start"],
                page_end=row["page_end"],
            )
            for row in rows
        ]

    # --- Chunk operations ---

    def insert_chunks(self, chunks: list[Chunk]) -> None:
        """Insert multiple chunks.

        Parameters:
            chunks: List of Chunk instances.
        """
        self._conn.executemany(
            """INSERT INTO chunks
            (id, document_id, section_id, chunk_index, text, token_count,
             page_start, page_end, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    c.id, c.document_id, c.section_id, c.chunk_index,
                    c.text, c.token_count, c.page_start, c.page_end,
                    json.dumps(c.metadata),
                )
                for c in chunks
            ],
        )
        self._conn.commit()

    def get_chunks(self, document_id: str) -> list[Chunk]:
        """Retrieve all chunks for a document.

        Parameters:
            document_id: Document identifier.

        Returns:
            List of Chunk instances ordered by chunk_index.
        """
        rows = self._conn.execute(
            "SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index",
            (document_id,),
        ).fetchall()
        return [
            Chunk(
                id=row["id"],
                document_id=row["document_id"],
                section_id=row["section_id"],
                chunk_index=row["chunk_index"],
                text=row["text"],
                token_count=row["token_count"],
                page_start=row["page_start"],
                page_end=row["page_end"],
                metadata=json.loads(row["metadata_json"]) if row["metadata_json"] else {},
            )
            for row in rows
        ]

    # --- Artifact operations ---

    def insert_artifact(self, artifact: ReadingArtifact) -> None:
        """Insert a reading artifact record.

        Parameters:
            artifact: ReadingArtifact instance.
        """
        self._conn.execute(
            """INSERT INTO artifacts
            (id, document_id, artifact_type, path, model_name, prompt_version, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                artifact.id,
                artifact.document_id,
                artifact.artifact_type,
                artifact.path,
                artifact.model_name,
                artifact.prompt_version,
                artifact.created_at.isoformat(),
            ),
        )
        self._conn.commit()

    def get_artifacts(self, document_id: str) -> list[ReadingArtifact]:
        """Retrieve all artifacts for a document.

        Parameters:
            document_id: Document identifier.

        Returns:
            List of ReadingArtifact instances.
        """
        rows = self._conn.execute(
            "SELECT * FROM artifacts WHERE document_id = ? ORDER BY created_at",
            (document_id,),
        ).fetchall()
        return [
            ReadingArtifact(
                id=row["id"],
                document_id=row["document_id"],
                artifact_type=row["artifact_type"],
                path=row["path"],
                model_name=row["model_name"] or "",
                prompt_version=row["prompt_version"] or "",
                created_at=datetime.fromisoformat(row["created_at"]),
            )
            for row in rows
        ]

    # --- Reading question operations ---

    def insert_question(self, question: ReadingQuestion) -> None:
        """Insert a reading question.

        Parameters:
            question: ReadingQuestion instance.
        """
        self._conn.execute(
            """INSERT INTO reading_questions
            (id, document_id, section_id, question, question_type, status, answer)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                question.id,
                question.document_id,
                question.section_id,
                question.question,
                question.question_type,
                question.status,
                question.answer,
            ),
        )
        self._conn.commit()

    def get_questions(self, document_id: str) -> list[ReadingQuestion]:
        """Retrieve all questions for a document.

        Parameters:
            document_id: Document identifier.

        Returns:
            List of ReadingQuestion instances.
        """
        rows = self._conn.execute(
            "SELECT * FROM reading_questions WHERE document_id = ?",
            (document_id,),
        ).fetchall()
        return [
            ReadingQuestion(
                id=row["id"],
                document_id=row["document_id"],
                section_id=row["section_id"],
                question=row["question"],
                question_type=row["question_type"],
                status=row["status"],
                answer=row["answer"],
            )
            for row in rows
        ]

    # --- Annotation overlay operations ---

    def insert_annotation_overlay(self, overlay: AnnotationOverlay) -> None:
        """Insert an annotation overlay record.

        Parameters:
            overlay: AnnotationOverlay instance.
        """
        self._conn.execute(
            """INSERT INTO annotation_overlays
            (id, document_id, annotation_hash, source_path, imported_at, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                overlay.id,
                overlay.document_id,
                overlay.annotation_hash,
                overlay.source_path,
                overlay.imported_at.isoformat(),
                json.dumps(overlay.metadata),
            ),
        )
        self._conn.commit()

    # --- Bulk delete (for permanent purge) ---

    def permanent_delete_document(self, doc_id: str) -> None:
        """Permanently delete a document and all related records.

        Parameters:
            doc_id: Document identifier.

        Raises:
            RuntimeError: If integrity check fails before or after deletion.
        """
        self.backup()
        self.integrity_check()

        with self._conn:
            self._conn.execute("DELETE FROM document_concepts WHERE document_id = ?", (doc_id,))
            self._conn.execute("DELETE FROM reading_questions WHERE document_id = ?", (doc_id,))
            self._conn.execute("DELETE FROM annotation_overlays WHERE document_id = ?", (doc_id,))
            self._conn.execute("DELETE FROM artifacts WHERE document_id = ?", (doc_id,))
            self._conn.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
            self._conn.execute("DELETE FROM sections WHERE document_id = ?", (doc_id,))
            self._conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))

        self.integrity_check()
        logger.info(f"Permanently deleted document {doc_id} and all related records")
