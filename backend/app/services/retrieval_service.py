import logging
from typing import Any
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.core.exceptions import (
    AuthorizationError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationAppError,
)
from app.db.chroma import query_chunks
from app.db.mongodb import get_database
from app.services.embedding_service import embed_query

logger = logging.getLogger(__name__)


def resolve_target_documents(user_id: str, document_ids: list[str]) -> list[str]:
    """Validate ownership and READY status of target documents for retrieval."""
    db = get_database()
    docs_col = db["documents"]

    try:
        if document_ids:
            unique_ids = list(dict.fromkeys(document_ids))
            found_docs = list(docs_col.find({"_id": {"$in": unique_ids}}))
            found_map = {str(doc["_id"]): doc for doc in found_docs}

            for doc_id in unique_ids:
                doc = found_map.get(doc_id)
                if doc is None:
                    raise NotFoundError(f"Selected document '{doc_id}' was not found.")
                if doc["user_id"] != user_id:
                    raise AuthorizationError("You do not have permission to query one or more selected documents.")
                if doc.get("status") != "READY":
                    raise ValidationAppError(
                        f"Document '{doc.get('filename', doc_id)}' is not ready for querying.",
                        error_code="DOCUMENT_NOT_READY",
                    )
            return unique_ids

        ready_docs = list(docs_col.find({"user_id": user_id, "status": "READY"}, {"_id": 1}))
        if not ready_docs:
            raise ValidationAppError(
                "No ready documents found in your knowledge base. Please upload a PDF or TXT document first.",
                error_code="NO_DOCUMENTS",
            )
        return [str(doc["_id"]) for doc in ready_docs]
    except (NotFoundError, AuthorizationError, ValidationAppError):
        raise
    except PyMongoError as exc:
        logger.error("Database error resolving target documents: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc


def retrieve_relevant_chunks(
    user_id: str,
    question: str,
    document_ids: list[str] | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    """Embed question, query ChromaDB with user isolation, and filter by relevance threshold."""
    settings = get_settings()
    target_doc_ids = resolve_target_documents(user_id=user_id, document_ids=document_ids or [])

    query_vector = embed_query(question)
    raw_results = query_chunks(
        query_embedding=query_vector,
        user_id=user_id,
        document_ids=target_doc_ids,
        top_k=settings.TOP_K,
    )

    documents_list = raw_results.get("documents") or [[]]
    metadatas_list = raw_results.get("metadatas") or [[]]
    distances_list = raw_results.get("distances") or [[]]

    docs = documents_list[0] if documents_list else []
    metas = metadatas_list[0] if metadatas_list else []
    dists = distances_list[0] if distances_list else []

    relevant_sources: list[dict[str, Any]] = []
    for idx, (text, meta, dist) in enumerate(zip(docs, metas, dists), start=1):
        if meta is None or text is None or dist is None:
            continue
        # Defense-in-depth user isolation check
        if str(meta.get("user_id", "")) != user_id:
            continue
        distance_val = float(dist)
        if distance_val <= settings.RELEVANCE_DISTANCE_THRESHOLD:
            relevant_sources.append(
                {
                    "source_id": f"source_{len(relevant_sources) + 1}",
                    "document_id": str(meta["document_id"]),
                    "filename": str(meta["filename"]),
                    "page_number": int(meta["page_number"]),
                    "chunk_text": str(text),
                    "distance": round(distance_val, 4),
                }
            )

    return relevant_sources, len(relevant_sources) > 0
