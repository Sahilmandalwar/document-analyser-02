from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, chat, documents
from app.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.db.chroma import get_chunks_collection
from app.db.mongodb import close_mongo_client, init_indexes, ping_database
from app.services.embedding_service import load_embedding_model

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize storage, databases, and the embedding model once at startup."""
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.chroma_storage_path.mkdir(parents=True, exist_ok=True)

    try:
        init_indexes()
        logger.info("MongoDB indexes initialized.")
    except Exception as exc:
        logger.warning("MongoDB unavailable at startup: %s", exc)

    try:
        get_chunks_collection()
        logger.info("ChromaDB collection initialized at %s.", settings.CHROMA_PATH)
    except Exception as exc:
        logger.warning("ChromaDB initialization warning: %s", exc)

    try:
        load_embedding_model()
    except Exception as exc:
        logger.warning("Embedding model preload warning: %s", exc)

    yield

    close_mongo_client()
    logger.info("KnowBase AI backend shutdown complete.")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="KnowBase AI API",
        description="Personal Knowledge Assistant powered by RAG, ChromaDB, MongoDB, and Google Gemini.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.FRONTEND_ORIGIN],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")

    @app.get("/api/v1/health", tags=["Health"], summary="Check API and database health")
    def health_check() -> dict:
        return {
            "success": True,
            "data": {
                "status": "ok",
                "mongodb_connected": ping_database(),
            },
        }

    return app


app = create_app()
