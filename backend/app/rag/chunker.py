import re
from typing import Any


def clean_text(text: str) -> str:
    """Normalize whitespace and strip control characters while preserving readable structure."""
    if not text:
        return ""
    # Remove null bytes and non-printable control characters except newlines/tabs
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Normalize Windows/Mac line endings
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse horizontal whitespace runs
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    # Collapse 3+ consecutive newlines into 2 newlines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    # Trim trailing spaces on each line
    cleaned = "\n".join(line.strip() for line in cleaned.split("\n"))
    return cleaned.strip()


def split_text_into_chunks(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[str]:
    """Split text into overlapping character chunks, preferring natural boundaries."""
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            # Prefer breaking on paragraph, newline, sentence end, or space in the second half of the window
            search_start = start + max(chunk_size // 2, 1)
            split_at = -1
            for sep in ("\n\n", "\n", ". ", " "):
                pos = text.rfind(sep, search_start, end)
                if pos != -1:
                    split_at = pos + len(sep) if sep != " " else pos
                    break
            if split_at > start:
                end = split_at

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break

        next_start = max(end - chunk_overlap, start + 1)
        start = next_start

    return chunks


def chunk_pages(
    pages: list[tuple[int, str]],
    document_id: str,
    user_id: str,
    filename: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[dict[str, Any]]:
    """Chunk extracted pages while preserving page-level provenance and metadata."""
    chunk_records: list[dict[str, Any]] = []
    chunk_index = 0

    for page_number, page_text in pages:
        cleaned = clean_text(page_text)
        if not cleaned:
            continue

        page_chunks = split_text_into_chunks(
            cleaned,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        for text_chunk in page_chunks:
            chunk_id = f"{document_id}_chunk_{chunk_index}"
            chunk_records.append(
                {
                    "id": chunk_id,
                    "text": text_chunk,
                    "metadata": {
                        "document_id": document_id,
                        "user_id": user_id,
                        "filename": filename,
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                    },
                }
            )
            chunk_index += 1

    return chunk_records
