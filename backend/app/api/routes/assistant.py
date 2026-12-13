"""Assistant Q&A routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID

from app.core.security import get_current_user_id
from app.services.assistant_service import (
    answer_question,
    get_conversations,
    get_conversation,
)
from app.schemas.assistant import (
    QuestionRequest,
    AnswerResponse,
    ConversationListItem,
    ConversationResponse,
)
from app.providers.factory import (
    get_current_provider_name,
    switch_to_adaption,
    switch_to_nvidia,
    test_provider,
)

router = APIRouter()


@router.post("/ask", response_model=AnswerResponse)
async def ask_question(
    request: QuestionRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Ask a question to the grounded assistant."""
    return await answer_question(UUID(user_id), request)


@router.get("/conversations", response_model=List[ConversationListItem])
async def list_conversations(
    user_id: str = Depends(get_current_user_id),
):
    """List all conversations for the user."""
    return await get_conversations(UUID(user_id))


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation_by_id(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get a conversation with all messages."""
    conversation = await get_conversation(UUID(conversation_id), UUID(user_id))
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return conversation


@router.get("/provider/status")
async def get_provider_status(
    user_id: str = Depends(get_current_user_id),
):
    """Get current AI provider status."""
    return {
        "current_provider": get_current_provider_name(),
        "available_providers": ["adaption", "nvidia"]
    }


@router.post("/provider/test")
async def test_providers(
    user_id: str = Depends(get_current_user_id),
):
    """Test all AI providers."""
    results = []
    for provider_name in ["adaption", "nvidia"]:
        result = await test_provider(provider_name)
        results.append(result)
    return {"results": results}


@router.post("/provider/switch")
async def switch_provider(
    body: dict,
    user_id: str = Depends(get_current_user_id),
):
    """Switch the active AI provider."""
    name = body.get("provider")
    if name not in ("adaption", "nvidia"):
        raise HTTPException(status_code=400, detail="Unknown provider")
    if name == "adaption":
        provider = await switch_to_adaption()
    else:
        provider = await switch_to_nvidia()
    return {"current_provider": provider.provider_name}