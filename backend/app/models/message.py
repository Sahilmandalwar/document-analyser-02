from datetime import datetime, timezone
from typing import Any, Literal

MessageRole = Literal["user", "assistant"]


def build_message_record(
    message_id: str,
    conversation_id: str,
    user_id: str,
    role: MessageRole,
    content: str,
    sources: list[dict[str, Any]] | None = None,
    context_found: bool | None = None,
) -> dict[str, Any]:
    """Create a MongoDB document dictionary for a chat message."""
    record: dict[str, Any] = {
        "_id": message_id,
        "conversation_id": conversation_id,
        "user_id": user_id,
        "role": role,
        "content": content,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if sources is not None:
        record["sources"] = sources
    if context_found is not None:
        record["context_found"] = context_found
    return record


def serialize_message(msg: dict[str, Any]) -> dict[str, Any]:
    """Serialize a MongoDB message document for API responses."""
    data: dict[str, Any] = {
        "id": str(msg["_id"]),
        "conversation_id": str(msg["conversation_id"]),
        "user_id": str(msg["user_id"]),
        "role": str(msg["role"]),
        "content": str(msg["content"]),
        "created_at": str(msg["created_at"]),
    }
    if "sources" in msg:
        data["sources"] = msg["sources"]
    if "context_found" in msg:
        data["context_found"] = msg["context_found"]
    return data
