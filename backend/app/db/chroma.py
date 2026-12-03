from __future__ import annotations

import logging
from typing import Any
import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection

from app.config import get_settings
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

COLLECTION_NAME = "knowbase_chunks"

_chroma_client: ClientAPI | None = None
_collection: Collection | None = None


def get_chroma_client() -> ClientAPI:
    """Return a singleton persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        settings = get_settings()
        settings.chroma_storage_path.mkdir(parents=True, exist_ok=True)
        try:
            _chroma_client = chromadb.PersistentClient(path=str(settings.chroma_storage_path))
        except Exception as exc:
            logger.error("Failed to initialize ChromaDB client: %s", exc)
            raise ServiceUnavailableError(
                "Vector database is currently unavailable",
                error_code="VECTOR_DB_UNAVAILABLE",
            ) from exc
    return _chroma_client


def get_chunks_collection() -> Collection:
    """Return the persistent ChromaDB collection configured for cosine distance."""
    global _collection
    if _collection is None:
        client = get_chroma_client()
        try:
            _collection = client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as exc:
            logger.error("Failed to access ChromaDB collection: %s", exc)
            raise ServiceUnavailableError(
                "Vector database collection is currently unavailable",
                error_code="VECTOR_DB_UNAVAILABLE",
            ) from exc
    return _collection


def upsert_chunks(
    ids: list[str],
    embeddings: list[list[float]],
    documents: list[str],
    metadatas: list[dict[str, Any]],
) -> None:
    """Persist chunk texts, embeddings, and metadata in ChromaDB."""
    if not ids:
        return
    collection = get_chunks_collection()
    try:
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
    except Exception as exc:
        logger.error("Failed to upsert chunks into ChromaDB: %s", exc)
        raise ServiceUnavailableError(
            "Failed to store document vectors in vector database",
            error_code="VECTOR_DB_UNAVAILABLE",
        ) from exc


def query_chunks(
    query_embedding: list[float],
    user_id: str,
    document_ids: list[str] | None = None,
    top_k: int = 4,
) -> dict[str, Any]:
    """Query ChromaDB for the top_k most similar chunks belonging to user_id."""
    collection = get_chunks_collection()
    if document_ids:
        where_filter: dict[str, Any] = {
            "$and": [
                {"user_id": user_id},
                {"document_id": {"$in": document_ids}},
            ]
        }
    else:
        where_filter = {"user_id": user_id}

    try:
        return collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        logger.error("Failed to query ChromaDB: %s", exc)
        raise ServiceUnavailableError(
            "Failed to search vector database",
            error_code="VECTOR_DB_UNAVAILABLE",
        ) from exc


def delete_document_chunks(user_id: str, document_id: str) -> None:
    """Delete all chunks for a specific document owned by user_id."""
    collection = get_chunks_collection()
    try:
        collection.delete(
            where={
                "$and": [
                    {"user_id": user_id},
                    {"document_id": document_id},
                ]
            }
        )
    except Exception as exc:
        logger.error("Failed to delete chunks for document %s: %s", document_id, exc)
        raise ServiceUnavailableError(
            "Failed to remove document vectors from vector database",
            error_code="VECTOR_DB_UNAVAILABLE",
        ) from exc


def count_document_chunks(user_id: str, document_id: str) -> int:
    """Return the number of chunks stored in ChromaDB for a given document and user."""
    collection = get_chunks_collection()
    try:
        result = collection.get(
            where={
                "$and": [
                    {"user_id": user_id},
                    {"document_id": document_id},
                ]
            },
            include=[],
        )
        return len(result.get("ids", []))
    except Exception as exc:
        logger.error("Failed to count chunks for document %s: %s", document_id, exc)
        raise ServiceUnavailableError(
            "Vector database is currently unavailable",
            error_code="VECTOR_DB_UNAVAILABLE",
        ) from exc
