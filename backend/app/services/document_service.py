import logging
from pathlib import Path
from typing import Any
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.core.exceptions import (
    AppException,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
)
from app.db.chroma import delete_document_chunks
from app.db.mongodb import get_database
from app.models.document import build_document_record, serialize_document
from app.services.ingestion_service import ingest_document
from app.utils.file_validation import (
    sanitize_filename,
    validate_file_content,
    validate_file_extension,
)
from app.utils.id_generator import generate_id

logger = logging.getLogger(__name__)


def upload_and_ingest_document(
    user_id: str,
    original_filename: str,
    file_bytes: bytes,
) -> dict[str, Any]:
    """Validate, store, extract, chunk, embed, and persist a user's document."""
    settings = get_settings()
    clean_name = sanitize_filename(original_filename)
    file_type = validate_file_extension(clean_name)
    validate_file_content(file_bytes, file_type, settings.max_file_size_bytes)

    db = get_database()
    docs_col = db["documents"]

    try:
        existing = docs_col.find_one(
            {
                "user_id": user_id,
                "filename": clean_name,
                "status": {"$in": ["READY", "PROCESSING"]},
            }
        )
    except PyMongoError as exc:
        logger.error("Database error checking duplicate filename: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    if existing is not None:
        raise ConflictError(
            f"A document named '{clean_name}' already exists in your knowledge base.",
            error_code="DUPLICATE_FILENAME",
        )

    document_id = generate_id("doc")
    stored_filename = f"{generate_id('file')}.{file_type}"
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    file_path = settings.upload_path / stored_filename

    try:
        file_path.write_bytes(file_bytes)
    except OSError as exc:
        logger.error("Failed to save uploaded file %s: %s", stored_filename, exc)
        raise ServiceUnavailableError("Failed to store uploaded file.", error_code="STORAGE_ERROR") from exc

    doc_record = build_document_record(
        document_id=document_id,
        user_id=user_id,
        filename=clean_name,
        stored_filename=stored_filename,
        file_type=file_type,
        file_path=str(file_path),
        status="PROCESSING",
    )

    try:
        docs_col.insert_one(doc_record)
    except PyMongoError as exc:
        file_path.unlink(missing_ok=True)
        logger.error("Failed to insert document metadata: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    try:
        total_pages, total_chunks = ingest_document(
            file_path=file_path,
            file_bytes=file_bytes,
            file_type=file_type,
            document_id=document_id,
            user_id=user_id,
            filename=clean_name,
        )
        docs_col.update_one(
            {"_id": document_id, "user_id": user_id},
            {
                "$set": {
                    "status": "READY",
                    "total_pages": total_pages,
                    "total_chunks": total_chunks,
                }
            },
        )
        updated_doc = docs_col.find_one({"_id": document_id, "user_id": user_id})
        if updated_doc is None:
            raise ServiceUnavailableError("Document record lost after ingestion.", error_code="DB_UNAVAILABLE")
        return serialize_document(updated_doc)

    except AppException as exc:
        # Clean up ChromaDB and physical file; remove record if validation error, else mark FAILED
        try:
            delete_document_chunks(user_id=user_id, document_id=document_id)
        except Exception:
            pass
        file_path.unlink(missing_ok=True)
        if exc.status_code == 400:
            docs_col.delete_one({"_id": document_id, "user_id": user_id})
        else:
            docs_col.update_one({"_id": document_id, "user_id": user_id}, {"$set": {"status": "FAILED"}})
        raise
    except Exception as exc:
        try:
            delete_document_chunks(user_id=user_id, document_id=document_id)
        except Exception:
            pass
        docs_col.update_one({"_id": document_id, "user_id": user_id}, {"$set": {"status": "FAILED"}})
        logger.exception("Unexpected ingestion failure for document %s: %s", document_id, exc)
        raise ServiceUnavailableError(
            "Document processing failed unexpectedly.",
            error_code="INGESTION_FAILED",
        ) from exc


def list_user_documents(user_id: str) -> list[dict[str, Any]]:
    """Return all documents belonging to the authenticated user."""
    db = get_database()
    try:
        cursor = db["documents"].find({"user_id": user_id}).sort("created_at", DESCENDING)
        return [serialize_document(doc) for doc in cursor]
    except PyMongoError as exc:
        logger.error("Database error listing documents for user %s: %s", user_id, exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc


def get_user_document(user_id: str, document_id: str) -> dict[str, Any]:
    """Fetch a single document after validating ownership."""
    db = get_database()
    try:
        doc = db["documents"].find_one({"_id": document_id})
    except PyMongoError as exc:
        logger.error("Database error fetching document %s: %s", document_id, exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    if doc is None:
        raise NotFoundError("Document not found.")
    if doc["user_id"] != user_id:
        raise AuthorizationError("You do not have permission to access this document.")

    return serialize_document(doc)


def delete_user_document(user_id: str, document_id: str) -> None:
    """Safely delete document vectors, physical file, and MongoDB metadata."""
    db = get_database()
    try:
        doc = db["documents"].find_one({"_id": document_id})
    except PyMongoError as exc:
        logger.error("Database error finding document %s for deletion: %s", document_id, exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    if doc is None:
        raise NotFoundError("Document not found.")
    if doc["user_id"] != user_id:
        raise AuthorizationError("You do not have permission to delete this document.")

    # 1. Remove vectors from ChromaDB first (raises ServiceUnavailableError if it fails)
    delete_document_chunks(user_id=user_id, document_id=document_id)

    # 2. Remove physical file
    file_path = Path(doc.get("file_path", ""))
    if file_path.exists():
        try:
            file_path.unlink()
        except OSError as exc:
            logger.error("Failed to delete physical file %s: %s", file_path, exc)
            raise ServiceUnavailableError(
                "Failed to delete stored document file.",
                error_code="CLEANUP_FAILED",
            ) from exc

    # 3. Remove MongoDB metadata and clean up conversation references
    try:
        result = db["documents"].delete_one({"_id": document_id, "user_id": user_id})
        if result.deleted_count == 0:
            raise NotFoundError("Document not found.")
        db["conversations"].update_many(
            {"user_id": user_id},
            {"$pull": {"document_ids": document_id}},
        )
    except NotFoundError:
        raise
    except PyMongoError as exc:
        logger.error("Failed to delete MongoDB metadata for document %s: %s", document_id, exc)
        raise ServiceUnavailableError(
            "Failed to remove document metadata from database.",
            error_code="CLEANUP_FAILED",
        ) from exc
