from fastapi import APIRouter, Depends, File, UploadFile, status

from app.dependencies import get_current_user
from app.schemas.document import (
    DocumentDeleteResponse,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentOut,
    DocumentUploadResponse,
)
from app.services.document_service import (
    delete_user_document,
    get_user_document,
    list_user_documents,
    upload_and_ingest_document,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and ingest a PDF or TXT document",
)
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict[str, str] = Depends(get_current_user),
) -> DocumentUploadResponse:
    file_bytes = await file.read()
    document = upload_and_ingest_document(
        user_id=current_user["id"],
        original_filename=file.filename or "",
        file_bytes=file_bytes,
    )
    return DocumentUploadResponse(
        success=True,
        message="Document uploaded and processed successfully",
        data={"document": DocumentOut(**document)},
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List authenticated user's documents",
)
def list_documents(
    current_user: dict[str, str] = Depends(get_current_user),
) -> DocumentListResponse:
    docs = list_user_documents(user_id=current_user["id"])
    return DocumentListResponse(
        success=True,
        data={"documents": [DocumentOut(**doc) for doc in docs]},
    )


@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse,
    summary="Get details for a specific document",
)
def get_document(
    document_id: str,
    current_user: dict[str, str] = Depends(get_current_user),
) -> DocumentDetailResponse:
    doc = get_user_document(user_id=current_user["id"], document_id=document_id)
    return DocumentDetailResponse(
        success=True,
        data={"document": DocumentOut(**doc)},
    )


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    summary="Delete a document, its vectors, and its stored file",
)
def delete_document(
    document_id: str,
    current_user: dict[str, str] = Depends(get_current_user),
) -> DocumentDeleteResponse:
    delete_user_document(user_id=current_user["id"], document_id=document_id)
    return DocumentDeleteResponse(
        success=True,
        message="Document deleted successfully",
    )
