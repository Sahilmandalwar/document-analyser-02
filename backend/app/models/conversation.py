from datetime import datetime, timezone
from typing import Any


def build_conversation_record(
    conversation_id: str,
    user_id: str,
    title: str,
    document_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Create a MongoDB document dictionary for a conversation."""
    now = datetime.now(timezone.utc).isoformat()
    return {
        "_id": conversation_id,
        "user_id": user_id,
        "title": title,
        "document_ids": document_ids or [],
        "created_at": now,
        "updated_at": now,
    }


def serialize_conversation(conv: dict[str, Any]) -> dict[str, Any]:
    """Serialize a MongoDB conversation document for API responses."""
    return {
        "id": str(conv["_id"]),
        "user_id": str(conv["user_id"]),
        "title": str(conv["title"]),
        "document_ids": list(conv.get("document_ids", [])),
        "created_at": str(conv["created_at"]),
        "updated_at": str(conv["updated_at"]),
    }
