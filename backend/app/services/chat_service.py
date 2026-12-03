import logging
from datetime import datetime, timezone
from typing import Any
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from app.core.exceptions import AuthorizationError, NotFoundError, ServiceUnavailableError
from app.db.mongodb import get_database
from app.models.conversation import build_conversation_record, serialize_conversation
from app.models.message import build_message_record, serialize_message
from app.rag.pipeline import run_rag_pipeline
from app.utils.id_generator import generate_id

logger = logging.getLogger(__name__)


def _derive_conversation_title(question: str) -> str:
    """Create a concise conversation title from the first user question without an extra LLM call."""
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 60:
        return cleaned
    return cleaned[:57].rstrip() + "..."


def ask_question(
    user_id: str,
    question: str,
    document_ids: list[str],
    conversation_id: str | None = None,
) -> dict[str, Any]:
    """Run RAG pipeline and persist user/assistant messages in a conversation."""
    db = get_database()
    convs_col = db["conversations"]
    msgs_col = db["messages"]

    try:
        if conversation_id:
            conv = convs_col.find_one({"_id": conversation_id})
            if conv is None:
                raise NotFoundError("Conversation not found.")
            if conv["user_id"] != user_id:
                raise AuthorizationError("You do not have permission to access this conversation.")
            active_conv_id = conversation_id
        else:
            active_conv_id = generate_id("conv")
            conv_record = build_conversation_record(
                conversation_id=active_conv_id,
                user_id=user_id,
                title=_derive_conversation_title(question),
                document_ids=document_ids,
            )
            convs_col.insert_one(conv_record)
    except (NotFoundError, AuthorizationError):
        raise
    except PyMongoError as exc:
        logger.error("Database error preparing conversation: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    rag_result = run_rag_pipeline(
        user_id=user_id,
        question=question,
        document_ids=document_ids,
    )

    user_msg_id = generate_id("msg")
    assistant_msg_id = generate_id("msg")

    user_msg = build_message_record(
        message_id=user_msg_id,
        conversation_id=active_conv_id,
        user_id=user_id,
        role="user",
        content=question,
    )
    assistant_msg = build_message_record(
        message_id=assistant_msg_id,
        conversation_id=active_conv_id,
        user_id=user_id,
        role="assistant",
        content=rag_result["answer"],
        sources=rag_result["sources"],
        context_found=rag_result["context_found"],
    )

    try:
        msgs_col.insert_many([user_msg, assistant_msg])
        convs_col.update_one(
            {"_id": active_conv_id, "user_id": user_id},
            {
                "$set": {
                    "document_ids": document_ids,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            },
        )
    except PyMongoError as exc:
        logger.error("Database error saving chat messages: %s", exc)
        raise ServiceUnavailableError("Failed to save chat messages.", error_code="DB_UNAVAILABLE") from exc

    return {
        "conversation_id": active_conv_id,
        "message_id": assistant_msg_id,
        "answer": rag_result["answer"],
        "context_found": rag_result["context_found"],
        "sources": rag_result["sources"],
    }


def list_user_conversations(user_id: str) -> list[dict[str, Any]]:
    """Return all conversations owned by user_id sorted by most recently updated."""
    db = get_database()
    try:
        cursor = db["conversations"].find({"user_id": user_id}).sort("updated_at", DESCENDING)
        return [serialize_conversation(conv) for conv in cursor]
    except PyMongoError as exc:
        logger.error("Database error listing conversations: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc


def get_conversation_detail(user_id: str, conversation_id: str) -> dict[str, Any]:
    """Return conversation metadata and chronological messages after ownership validation."""
    db = get_database()
    try:
        conv = db["conversations"].find_one({"_id": conversation_id})
        if conv is None:
            raise NotFoundError("Conversation not found.")
        if conv["user_id"] != user_id:
            raise AuthorizationError("You do not have permission to access this conversation.")

        msg_cursor = (
            db["messages"]
            .find({"conversation_id": conversation_id, "user_id": user_id})
            .sort("created_at", ASCENDING)
        )
        return {
            "conversation": serialize_conversation(conv),
            "messages": [serialize_message(msg) for msg in msg_cursor],
        }
    except (NotFoundError, AuthorizationError):
        raise
    except PyMongoError as exc:
        logger.error("Database error fetching conversation %s: %s", conversation_id, exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc


def delete_user_conversation(user_id: str, conversation_id: str) -> None:
    """Delete a conversation and all its associated messages after ownership validation."""
    db = get_database()
    try:
        conv = db["conversations"].find_one({"_id": conversation_id})
        if conv is None:
            raise NotFoundError("Conversation not found.")
        if conv["user_id"] != user_id:
            raise AuthorizationError("You do not have permission to delete this conversation.")

        db["messages"].delete_many({"conversation_id": conversation_id, "user_id": user_id})
        db["conversations"].delete_one({"_id": conversation_id, "user_id": user_id})
    except (NotFoundError, AuthorizationError):
        raise
    except PyMongoError as exc:
        logger.error("Database error deleting conversation %s: %s", conversation_id, exc)
        raise ServiceUnavailableError("Failed to delete conversation.", error_code="DB_UNAVAILABLE") from exc
