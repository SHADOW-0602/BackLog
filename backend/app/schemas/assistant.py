"""Assistant Q&A schemas."""

from datetime import datetime
from typing import Optional, List, Literal
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class Citation(BaseModel):
    document_id: UUID
    page: int
    chunk_id: UUID
    excerpt: Optional[str] = None


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    subject_id: Optional[UUID] = None
    document_ids: Optional[List[UUID]] = None
    language: Optional[Literal["en", "hi", "hinglish"]] = None


class AnswerResponse(BaseModel):
    answer: str
    citations: List[Citation]
    insufficient_context: bool
    conversation_id: UUID


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    citations: List[Citation] = []
    timestamp: datetime


class ConversationBase(BaseModel):
    subject_id: Optional[UUID] = None
    title: Optional[str] = None


class ConversationCreate(ConversationBase):
    pass


class ConversationResponse(ConversationBase):
    id: UUID
    user_id: UUID
    messages: List[ConversationMessage] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationListItem(BaseModel):
    id: UUID
    title: Optional[str] = None
    subject_id: Optional[UUID] = None
    message_count: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)