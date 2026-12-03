from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: str
    user_id: str
    filename: str
    stored_filename: str
    file_type: str
    status: str
    total_pages: int
    total_chunks: int
    created_at: str


class DocumentUploadResponse(BaseModel):
    success: bool = True
    message: str
    data: dict[str, DocumentOut]


class DocumentListResponse(BaseModel):
    success: bool = True
    data: dict[str, list[DocumentOut]]


class DocumentDetailResponse(BaseModel):
    success: bool = True
    data: dict[str, DocumentOut]


class DocumentDeleteResponse(BaseModel):
    success: bool = True
    message: str
