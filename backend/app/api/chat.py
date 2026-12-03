from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.schemas.chat import (
    AskData,
    AskRequest,
    AskResponse,
    ConversationDeleteResponse,
    ConversationDetailData,
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationOut,
    MessageOut,
)
from app.services.chat_service import (
    ask_question,
    delete_user_conversation,
    get_conversation_detail,
    list_user_conversations,
)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post(
    "/ask",
    response_model=AskResponse,
    summary="Ask a natural-language question grounded in uploaded documents",
)
def ask(
    payload: AskRequest,
    current_user: dict[str, str] = Depends(get_current_user),
) -> AskResponse:
    result = ask_question(
        user_id=current_user["id"],
        question=payload.question,
        document_ids=payload.document_ids,
        conversation_id=payload.conversation_id,
    )
    return AskResponse(success=True, data=AskData(**result))


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    summary="List authenticated user's conversations",
)
def list_conversations(
    current_user: dict[str, str] = Depends(get_current_user),
) -> ConversationListResponse:
    convs = list_user_conversations(user_id=current_user["id"])
    return ConversationListResponse(
        success=True,
        data={"conversations": [ConversationOut(**c) for c in convs]},
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Get a conversation and its message history",
)
def get_conversation(
    conversation_id: str,
    current_user: dict[str, str] = Depends(get_current_user),
) -> ConversationDetailResponse:
    detail = get_conversation_detail(user_id=current_user["id"], conversation_id=conversation_id)
    return ConversationDetailResponse(
        success=True,
        data=ConversationDetailData(
            conversation=ConversationOut(**detail["conversation"]),
            messages=[MessageOut(**m) for m in detail["messages"]],
        ),
    )


@router.delete(
    "/conversations/{conversation_id}",
    response_model=ConversationDeleteResponse,
    summary="Delete a conversation and all its messages",
)
def delete_conversation(
    conversation_id: str,
    current_user: dict[str, str] = Depends(get_current_user),
) -> ConversationDeleteResponse:
    delete_user_conversation(user_id=current_user["id"], conversation_id=conversation_id)
    return ConversationDeleteResponse(
        success=True,
        message="Conversation deleted successfully",
    )
