from fastapi import Request

from app.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.services.auth_service import get_user_by_id


def get_current_user(request: Request) -> dict[str, str]:
    """Extract and validate the JWT from the HTTP-only cookie and return the user."""
    settings = get_settings()
    token = request.cookies.get(settings.COOKIE_NAME)
    if not token:
        raise AuthenticationError("Authentication required. Please log in.", error_code="NOT_AUTHENTICATED")

    payload = decode_access_token(token)
    user_id = str(payload["sub"])
    return get_user_by_id(user_id)
