import logging
from google import genai
from google.genai import errors as genai_errors

from app.config import get_settings
from app.core.exceptions import RateLimitError, ServiceUnavailableError

logger = logging.getLogger(__name__)


def generate_grounded_answer(prompt: str) -> str:
    """Call Google Gemini using the official google-genai SDK with robust error handling."""
    settings = get_settings()
    api_key = (settings.GEMINI_API_KEY or "").strip()

    if not api_key or api_key == "your_gemini_api_key":
        raise ServiceUnavailableError(
            "Gemini API key is not configured. Please set GEMINI_API_KEY in backend/.env.",
            error_code="GEMINI_NOT_CONFIGURED",
        )

    client = genai.Client(
        api_key=api_key,
        http_options={"timeout": 30000},
    )

    candidate_models = list(
        dict.fromkeys(
            [
                settings.GEMINI_MODEL,
                "gemini-3.5-flash-lite",
                "gemini-3.1-flash-lite",
                "gemini-4-argon",
            ]
        )
    )

    answer = ""
    last_exc: Exception | None = None
    for model_name in candidate_models:
        try:
            logger.info("Calling Gemini model=%s", model_name)
            interaction = client.interactions.create(
                model=model_name,
                input=prompt,
                store=False,
            )
            answer = (interaction.output_text or "").strip()
            last_exc = None
            break
        except genai_errors.APIError as exc:
            status_code = getattr(exc, "code", None)
            logger.error("Gemini APIError on %s (code=%s): %s", model_name, status_code, exc)
            if status_code == 429:
                raise RateLimitError("Gemini API rate limit exceeded. Please wait a moment and try again.") from exc
            if status_code in (401, 403):
                raise ServiceUnavailableError(
                    "Gemini API authentication failed. Please check GEMINI_API_KEY.",
                    error_code="GEMINI_AUTH_ERROR",
                ) from exc
            if status_code == 503 or "service_unavailable" in str(exc).lower():
                last_exc = exc
                continue
            raise ServiceUnavailableError(
                "Gemini AI service is currently unavailable. Please try again later.",
                error_code="GEMINI_API_ERROR",
            ) from exc
        except TimeoutError as exc:
            logger.error("Gemini API request timed out on %s: %s", model_name, exc)
            raise ServiceUnavailableError(
                "AI response timed out. Please try again.",
                error_code="GEMINI_TIMEOUT",
            ) from exc
        except Exception as exc:
            if "503" in str(exc) or "service_unavailable" in str(exc).lower():
                logger.warning("Gemini 503 on %s, trying fallback if available: %s", model_name, exc)
                last_exc = exc
                continue
            logger.exception("Unexpected Gemini SDK error on %s: %s", model_name, type(exc).__name__)
            raise ServiceUnavailableError(
                "Failed to generate AI response.",
                error_code="GEMINI_API_ERROR",
            ) from exc

    if last_exc is not None:
        raise ServiceUnavailableError(
            "Gemini AI models are temporarily experiencing high demand. Please try again shortly.",
            error_code="GEMINI_SERVICE_UNAVAILABLE",
        ) from last_exc

    if not answer:
        raise ServiceUnavailableError(
            "The AI model returned an empty response. Please try rephrasing your question.",
            error_code="EMPTY_LLM_RESPONSE",
        )

    return answer
