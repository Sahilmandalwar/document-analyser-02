import logging
import certifi
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """Return a singleton MongoClient instance."""
    global _client
    if _client is None:
        settings = get_settings()
        client_kwargs: dict = {
            "serverSelectionTimeoutMS": 5000,
            "connectTimeoutMS": 5000,
        }
        uri_lower = settings.MONGODB_URI.lower()
        if uri_lower.startswith("mongodb+srv://") or "tls=true" in uri_lower or "ssl=true" in uri_lower:
            client_kwargs["tlsCAFile"] = certifi.where()

        _client = MongoClient(settings.MONGODB_URI, **client_kwargs)
    return _client


def get_database() -> Database:
    """Return the configured MongoDB database instance."""
    settings = get_settings()
    return get_mongo_client()[settings.MONGODB_DATABASE]


def ping_database() -> bool:
    """Verify MongoDB connectivity."""
    try:
        get_mongo_client().admin.command("ping")
        return True
    except PyMongoError as exc:
        logger.error("MongoDB ping failed: %s", exc)
        return False


def init_indexes() -> None:
    """Ensure required indexes exist in MongoDB."""
    try:
        db = get_database()
        db["users"].create_index([("email", ASCENDING)], unique=True, name="idx_users_email_unique")
        db["documents"].create_index(
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            name="idx_documents_user_created",
        )
        db["documents"].create_index(
            [("user_id", ASCENDING), ("filename", ASCENDING)],
            name="idx_documents_user_filename",
        )
        db["conversations"].create_index(
            [("user_id", ASCENDING), ("updated_at", DESCENDING)],
            name="idx_conversations_user_updated",
        )
        db["messages"].create_index(
            [("conversation_id", ASCENDING), ("created_at", ASCENDING)],
            name="idx_messages_conv_created",
        )
        db["messages"].create_index([("user_id", ASCENDING)], name="idx_messages_user")
    except PyMongoError as exc:
        logger.error("Failed to initialize MongoDB indexes: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc


def close_mongo_client() -> None:
    """Close the MongoClient connection on shutdown."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
