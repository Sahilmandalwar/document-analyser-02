from datetime import datetime, timezone
from typing import Any, Literal

DocumentStatus = Literal["PROCESSING", "READY", "FAILED"]


def build_document_record(
    document_id: str,
    user_id: str,
    filename: str,
    stored_filename: str,
    file_type: str,
    file_path: str,
    status: DocumentStatus = "PROCESSING",
    total_pages: int = 0,
    total_chunks: int = 0,
) -> dict[str, Any]:
    """Create a MongoDB document dictionary for an uploaded document."""
    return {
        "_id": document_id,
        "user_id": user_id,
        "filename": filename,
        "stored_filename": stored_filename,
        "file_type": file_type,
        "file_path": file_path,
        "status": status,
        "total_pages": total_pages,
        "total_chunks": total_chunks,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def serialize_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Serialize a MongoDB document record for API responses."""
    return {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "filename": str(doc["filename"]),
        "stored_filename": str(doc["stored_filename"]),
        "file_type": str(doc["file_type"]),
        "status": str(doc["status"]),
        "total_pages": int(doc.get("total_pages", 0)),
        "total_chunks": int(doc.get("total_chunks", 0)),
        "created_at": str(doc["created_at"]),
    }
