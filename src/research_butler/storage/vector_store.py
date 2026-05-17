"""Chroma-based vector store for semantic search.

Manages document chunk embeddings using Chroma's local embedding function.
Supports index versioning, inactive marking for soft-deleted documents,
and filtered queries.
"""

import logging
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from research_butler.models import Chunk

logger = logging.getLogger(__name__)

INDEX_VERSION_KEY = "index_version"
DOCUMENT_ID_KEY = "document_id"
SECTION_ID_KEY = "section_id"
ACTIVE_KEY = "active"


class VectorStore:
    """Chroma vector store manager.

    Parameters:
        persist_dir: Directory for Chroma persistence.
        collection_name: Name of the Chroma collection.
    """

    def __init__(self, persist_dir: Path, collection_name: str = "research_butler") -> None:
        self._persist_dir = persist_dir
        persist_dir.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            f"Vector store initialized: collection='{collection_name}', "
            f"count={self._collection.count()}"
        )

    def index_chunks(
        self,
        chunks: list[Chunk],
        index_version: str = "v1",
    ) -> int:
        """Index document chunks into the vector store.

        Parameters:
            chunks: List of Chunk instances to index.
            index_version: Version identifier for this indexing run.

        Returns:
            Number of chunks successfully indexed.
        """
        if not chunks:
            return 0

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, str]] = []

        for chunk in chunks:
            ids.append(chunk.id)
            documents.append(chunk.text)
            metadatas.append({
                DOCUMENT_ID_KEY: chunk.document_id,
                SECTION_ID_KEY: chunk.section_id or "",
                INDEX_VERSION_KEY: index_version,
                ACTIVE_KEY: "true",
                "chunk_index": str(chunk.chunk_index),
                "token_count": str(chunk.token_count),
                "block_type": chunk.metadata.get("block_type", "text"),
            })

        # Chroma has batch size limits; process in batches of 100
        batch_size = 100
        indexed = 0
        for i in range(0, len(ids), batch_size):
            batch_end = min(i + batch_size, len(ids))
            self._collection.upsert(
                ids=ids[i:batch_end],
                documents=documents[i:batch_end],
                metadatas=metadatas[i:batch_end],
            )
            indexed += batch_end - i

        logger.info(f"Indexed {indexed} chunks with index_version='{index_version}'")
        return indexed

    def query(
        self,
        query_text: str,
        document_id: str | None = None,
        top_k: int = 5,
        include_inactive: bool = False,
    ) -> list[dict[str, str | float | dict[str, str]]]:
        """Query the vector store for similar chunks.

        Parameters:
            query_text: Query text for similarity search.
            document_id: Optional filter to restrict search to a specific document.
            top_k: Number of results to return.
            include_inactive: Whether to include inactive (soft-deleted) entries.

        Returns:
            List of result dictionaries with id, text, distance, and metadata.
        """
        where_filter: dict[str, str | dict[str, str]] = {}

        if document_id and not include_inactive:
            where_filter = {
                "$and": [
                    {DOCUMENT_ID_KEY: document_id},
                    {ACTIVE_KEY: "true"},
                ]
            }
        elif document_id:
            where_filter = {DOCUMENT_ID_KEY: document_id}
        elif not include_inactive:
            where_filter = {ACTIVE_KEY: "true"}

        results = self._collection.query(
            query_texts=[query_text],
            n_results=top_k,
            where=where_filter if where_filter else None,
        )

        output: list[dict[str, str | float | dict[str, str]]] = []
        if results["ids"] and results["ids"][0]:
            for i, chunk_id in enumerate(results["ids"][0]):
                output.append({
                    "id": chunk_id,
                    "text": results["documents"][0][i] if results["documents"] else "",
                    "distance": results["distances"][0][i] if results["distances"] else 0.0,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                })

        return output

    def mark_inactive(self, document_id: str) -> int:
        """Mark all chunks of a document as inactive (for soft-delete).

        Parameters:
            document_id: Document identifier.

        Returns:
            Number of chunks marked inactive.
        """
        results = self._collection.get(
            where={DOCUMENT_ID_KEY: document_id},
        )

        if not results["ids"]:
            return 0

        # Update metadata to mark as inactive
        updated_metadatas = []
        for meta in results["metadatas"]:
            updated = dict(meta)
            updated[ACTIVE_KEY] = "false"
            updated_metadatas.append(updated)

        self._collection.update(
            ids=results["ids"],
            metadatas=updated_metadatas,
        )

        count = len(results["ids"])
        logger.info(f"Marked {count} chunks inactive for document {document_id}")
        return count

    def delete_document_chunks(self, document_id: str) -> int:
        """Permanently delete all chunks of a document.

        Parameters:
            document_id: Document identifier.

        Returns:
            Number of chunks deleted.
        """
        results = self._collection.get(
            where={DOCUMENT_ID_KEY: document_id},
        )

        if not results["ids"]:
            return 0

        self._collection.delete(ids=results["ids"])
        count = len(results["ids"])
        logger.info(f"Permanently deleted {count} chunks for document {document_id}")
        return count

    def get_chunk_texts(self, chunk_ids: list[str]) -> list[str]:
        """Retrieve chunk texts by IDs.

        Parameters:
            chunk_ids: List of chunk identifiers.

        Returns:
            List of chunk text contents.
        """
        if not chunk_ids:
            return []

        results = self._collection.get(ids=chunk_ids)
        return results["documents"] if results["documents"] else []

    @property
    def count(self) -> int:
        """Get total number of entries in the collection."""
        return self._collection.count()
