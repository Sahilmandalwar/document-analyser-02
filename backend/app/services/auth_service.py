import logging
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import AuthenticationError, ConflictError, ServiceUnavailableError
from app.core.security import hash_password, verify_password
from app.db.mongodb import get_database
from app.models.user import build_user_document, serialize_user
from app.utils.id_generator import generate_id

logger = logging.getLogger(__name__)


def register_user(name: str, email: str, password: str) -> dict[str, str]:
    """Register a new user account with a hashed password."""
    normalized_email = email.strip().lower()
    db = get_database()
    users_col = db["users"]

    try:
        existing = users_col.find_one({"email": normalized_email})
        if existing is not None:
            raise ConflictError("An account with this email already exists.", error_code="DUPLICATE_EMAIL")

        user_id = generate_id("user")
        password_hash = hash_password(password)
        user_doc = build_user_document(
            user_id=user_id,
            name=name,
            email=normalized_email,
            password_hash=password_hash,
        )
        users_col.insert_one(user_doc)
        return serialize_user(user_doc)
    except ConflictError:
        raise
    except DuplicateKeyError as exc:
        raise ConflictError("An account with this email already exists.", error_code="DUPLICATE_EMAIL") from exc
    except PyMongoError as exc:
        logger.error("Database error during user registration: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc


def authenticate_user(email: str, password: str) -> dict[str, str]:
    """Verify user credentials and return the serialized user profile."""
    normalized_email = email.strip().lower()
    db = get_database()
    try:
        user_doc = db["users"].find_one({"email": normalized_email})
    except PyMongoError as exc:
        logger.error("Database error during login: %s", exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    if user_doc is None or not verify_password(password, user_doc.get("password_hash", "")):
        raise AuthenticationError("Invalid email or password.", error_code="INVALID_CREDENTIALS")

    return serialize_user(user_doc)


def get_user_by_id(user_id: str) -> dict[str, str]:
    """Fetch an authenticated user's profile by user ID."""
    db = get_database()
    try:
        user_doc = db["users"].find_one({"_id": user_id})
    except PyMongoError as exc:
        logger.error("Database error fetching user %s: %s", user_id, exc)
        raise ServiceUnavailableError("Database is currently unavailable", error_code="DB_UNAVAILABLE") from exc

    if user_doc is None:
        raise AuthenticationError("Authenticated user no longer exists.", error_code="USER_NOT_FOUND")

    return serialize_user(user_doc)
