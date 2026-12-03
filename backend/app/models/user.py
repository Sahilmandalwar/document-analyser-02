from datetime import datetime, timezone
from typing import Any


def build_user_document(user_id: str, name: str, email: str, password_hash: str) -> dict[str, Any]:
    """Create a MongoDB document dictionary for a user."""
    now = datetime.now(timezone.utc).isoformat()
    return {
        "_id": user_id,
        "name": name.strip(),
        "email": email.strip().lower(),
        "password_hash": password_hash,
        "created_at": now,
    }


def serialize_user(user_doc: dict[str, Any]) -> dict[str, str]:
    """Serialize a MongoDB user document for API responses (never exposing password_hash)."""
    return {
        "id": str(user_doc["_id"]),
        "name": str(user_doc["name"]),
        "email": str(user_doc["email"]),
    }
