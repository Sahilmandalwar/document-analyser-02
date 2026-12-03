from pathlib import Path
from app.core.exceptions import ValidationAppError

ALLOWED_EXTENSIONS = {".pdf", ".txt"}


def sanitize_filename(original_filename: str) -> str:
    """Strip directory components to prevent path traversal and validate non-empty filename."""
    if not original_filename:
        raise ValidationAppError("Filename is required")
    clean = Path(original_filename).name.strip()
    if not clean or clean in {".", ".."}:
        raise ValidationAppError("Invalid filename")
    return clean


def validate_file_extension(filename: str) -> str:
    """Return normalized file type ('pdf' or 'txt') or raise ValidationAppError."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationAppError(
            "Unsupported file type. Only PDF and TXT files are allowed.",
            error_code="UNSUPPORTED_FILE_TYPE",
        )
    return ext.lstrip(".")


def validate_file_content(file_bytes: bytes, file_type: str, max_bytes: int) -> None:
    """Validate file size and basic magic-byte/content integrity."""
    if not file_bytes or len(file_bytes) == 0:
        raise ValidationAppError("Uploaded file is empty.", error_code="EMPTY_DOCUMENT")

    if len(file_bytes) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationAppError(
            f"File exceeds maximum allowed size of {max_mb} MB.",
            error_code="FILE_TOO_LARGE",
        )

    if file_type == "pdf":
        # PDF files must start with %PDF- (allow minor leading whitespace)
        header = file_bytes[:1024].lstrip()
        if not header.startswith(b"%PDF-"):
            raise ValidationAppError(
                "Invalid PDF content. The file does not appear to be a valid PDF.",
                error_code="INVALID_PDF",
            )
    elif file_type == "txt":
        # Reject obvious binary files containing null bytes
        if b"\x00" in file_bytes[:4096]:
            raise ValidationAppError(
                "Invalid TXT content. Binary files cannot be uploaded as TXT.",
                error_code="INVALID_TXT",
            )
