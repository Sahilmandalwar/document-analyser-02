import logging
from sentence_transformers import SentenceTransformer

from app.config import get_settings
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

_model: SentenceTransformer | None = None


def load_embedding_model() -> SentenceTransformer:
    """Load the SentenceTransformer model once and cache it for reuse."""
    global _model
    if _model is None:
        settings = get_settings()
        logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
        try:
            _model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info("Embedding model loaded successfully.")
        except Exception as exc:
            logger.error("Failed to load embedding model %s: %s", settings.EMBEDDING_MODEL, exc)
            raise ServiceUnavailableError(
                "Embedding model is unavailable.",
                error_code="EMBEDDING_FAILURE",
            ) from exc
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate 384-dimensional embeddings for a batch of text chunks."""
    if not texts:
        return []
    model = load_embedding_model()
    try:
        vectors = model.encode(
            texts,
            batch_size=32,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return [vec.tolist() for vec in vectors]
    except Exception as exc:
        logger.error("Failed to generate embeddings for %d texts: %s", len(texts), exc)
        raise ServiceUnavailableError(
            "Failed to generate document embeddings.",
            error_code="EMBEDDING_FAILURE",
        ) from exc


def embed_query(query: str) -> list[float]:
    """Generate an embedding vector for a user question using the same model."""
    model = load_embedding_model()
    try:
        vector = model.encode(
            query,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return vector.tolist()
    except Exception as exc:
        logger.error("Failed to generate query embedding: %s", exc)
        raise ServiceUnavailableError(
            "Failed to generate question embedding.",
            error_code="EMBEDDING_FAILURE",
        ) from exc
