from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from app.config import get_settings
from app.core.exceptions import AuthenticationError


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(subject: str, extra_claims: dict | None = None) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict = {
        "sub": subject,
        "iat": now,
        "exp": expire,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if not payload.get("sub"):
            raise AuthenticationError("Invalid authentication token", error_code="INVALID_TOKEN")
        return payload
    except ExpiredSignatureError as exc:
        raise AuthenticationError("Session expired. Please log in again.", error_code="TOKEN_EXPIRED") from exc
    except InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token", error_code="INVALID_TOKEN") from exc
