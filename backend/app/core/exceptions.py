import logging
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception with HTTP status code and structured error code."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "APP_ERROR",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class AuthenticationError(AppException):
    def __init__(self, message: str = "Authentication required", error_code: str = "UNAUTHORIZED") -> None:
        super().__init__(message=message, status_code=status.HTTP_401_UNAUTHORIZED, error_code=error_code)


class AuthorizationError(AppException):
    def __init__(self, message: str = "You do not have permission to access this resource") -> None:
        super().__init__(message=message, status_code=status.HTTP_403_FORBIDDEN, error_code="FORBIDDEN")


class ConflictError(AppException):
    def __init__(self, message: str, error_code: str = "CONFLICT") -> None:
        super().__init__(message=message, status_code=status.HTTP_409_CONFLICT, error_code=error_code)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND, error_code="NOT_FOUND")


class ValidationAppError(AppException):
    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR") -> None:
        super().__init__(message=message, status_code=status.HTTP_400_BAD_REQUEST, error_code=error_code)


class ServiceUnavailableError(AppException):
    def __init__(self, message: str = "Service temporarily unavailable", error_code: str = "SERVICE_UNAVAILABLE") -> None:
        super().__init__(message=message, status_code=status.HTTP_503_SERVICE_UNAVAILABLE, error_code=error_code)


class RateLimitError(AppException):
    def __init__(self, message: str = "Rate limit exceeded. Please try again shortly.") -> None:
        super().__init__(message=message, status_code=status.HTTP_429_TOO_MANY_REQUESTS, error_code="RATE_LIMITED")


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers that never leak stack traces or secrets."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "error_code": exc.error_code,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = exc.errors()
        first_msg = "Invalid request input"
        if errors:
            err = errors[0]
            loc = " -> ".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Invalid value")
            first_msg = f"{loc}: {msg}" if loc else msg
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "success": False,
                "message": first_msg,
                "error_code": "VALIDATION_ERROR",
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": "An unexpected internal error occurred. Please try again later.",
                "error_code": "INTERNAL_ERROR",
            },
        )
