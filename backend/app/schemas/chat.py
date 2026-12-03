from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    document_ids: list[str] = Field(default_factory=list)
    conversation_id: str | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty")
        return cleaned


class SourceCitation(BaseModel):
    source_id: str
    document_id: str
    filename: str
    page_number: int
    chunk_text: str
    distance: float


class AskData(BaseModel):
    conversation_id: str
    message_id: str
    answer: str
    context_found: bool
    sources: list[SourceCitation]


class AskResponse(BaseModel):
    success: bool = True
    data: AskData


class ConversationOut(BaseModel):
    id: str
    user_id: str
    title: str
    document_ids: list[str]
    created_at: str
    updated_at: str


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    user_id: str
    role: str
    content: str
    created_at: str
    sources: list[SourceCitation] | None = None
    context_found: bool | None = None


class ConversationListResponse(BaseModel):
    success: bool = True
    data: dict[str, list[ConversationOut]]


class ConversationDetailData(BaseModel):
    conversation: ConversationOut
    messages: list[MessageOut]


class ConversationDetailResponse(BaseModel):
    success: bool = True
    data: ConversationDetailData


class ConversationDeleteResponse(BaseModel):
    success: bool = True
    message: str
