import logging
from pathlib import Path
import pymupdf

from app.config import get_settings
from app.core.exceptions import ValidationAppError
from app.db.chroma import upsert_chunks
from app.rag.chunker import chunk_pages, clean_text
from app.services.embedding_service import embed_texts

logger = logging.getLogger(__name__)


def extract_pdf_pages(file_path: Path) -> tuple[list[tuple[int, str]], int]:
    """Extract text page by page from a PDF file using PyMuPDF."""
    try:
        doc = pymupdf.open(file_path)
    except Exception as exc:
        logger.warning("Failed to open PDF %s: %s", file_path.name, exc)
        raise ValidationAppError(
            "Corrupted or unreadable PDF file.",
            error_code="CORRUPTED_PDF",
        ) from exc

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValidationAppError(
                "The uploaded PDF has no pages.",
                error_code="EMPTY_DOCUMENT",
            )

        pages: list[tuple[int, str]] = []
        for idx, page in enumerate(doc):
            raw_text = page.get_text("text") or ""
            cleaned = clean_text(raw_text)
            if cleaned:
                pages.append((idx + 1, cleaned))

        if not pages:
            raise ValidationAppError(
                "No extractable text found in the PDF. Scanned or image-only PDFs are not supported.",
                error_code="NO_EXTRACTABLE_TEXT",
            )
        return pages, total_pages
    finally:
        doc.close()


def extract_txt_pages(file_bytes: bytes) -> tuple[list[tuple[int, str]], int]:
    """Decode a TXT file gracefully and return it as page 1."""
    decoded: str | None = None
    for encoding in ("utf-8-sig", "utf-8"):
        try:
            decoded = file_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        # Graceful fallback with replacement characters for non-UTF-8 bytes
        decoded = file_bytes.decode("utf-8", errors="replace")

    cleaned = clean_text(decoded)
    if not cleaned:
        raise ValidationAppError(
            "The uploaded TXT file contains no extractable text.",
            error_code="NO_EXTRACTABLE_TEXT",
        )
    return [(1, cleaned)], 1


def ingest_document(
    file_path: Path,
    file_bytes: bytes,
    file_type: str,
    document_id: str,
    user_id: str,
    filename: str,
) -> tuple[int, int]:
    """Extract text, chunk with provenance, embed, and persist vectors in ChromaDB."""
    settings = get_settings()

    if file_type == "pdf":
        pages, total_pages = extract_pdf_pages(file_path)
    elif file_type == "txt":
        pages, total_pages = extract_txt_pages(file_bytes)
    else:
        raise ValidationAppError("Unsupported file type.", error_code="UNSUPPORTED_FILE_TYPE")

    chunk_records = chunk_pages(
        pages=pages,
        document_id=document_id,
        user_id=user_id,
        filename=filename,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )

    if not chunk_records:
        raise ValidationAppError(
            "Document produced no valid text chunks after processing.",
            error_code="NO_EXTRACTABLE_TEXT",
        )

    ids = [rec["id"] for rec in chunk_records]
    texts = [rec["text"] for rec in chunk_records]
    metadatas = [rec["metadata"] for rec in chunk_records]

    embeddings = embed_texts(texts)
    upsert_chunks(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

    return total_pages, len(chunk_records)
