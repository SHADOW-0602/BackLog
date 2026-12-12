"""Document and extraction schemas."""

from datetime import datetime
from typing import Optional, List, Literal
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class DocumentBase(BaseModel):
    filename: str
    file_size: int
    mime_type: str
    document_type: Literal["syllabus", "notes", "past_paper", "notice"]
    subject_id: Optional[UUID] = None


class DocumentCreate(DocumentBase):
    user_id: UUID
    storage_path: str
    file_hash: str


class DocumentResponse(DocumentBase):
    id: UUID
    user_id: UUID
    status: Literal["uploaded", "queued", "processing", "review_required", "completed", "failed"]
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentChunkBase(BaseModel):
    document_id: UUID
    page_number: int
    chunk_index: int
    text: str
    token_count: int


class DocumentChunkResponse(DocumentChunkBase):
    id: UUID
    embedding: Optional[List[float]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExtractionTopic(BaseModel):
    name: str
    source_pages: List[int]
    needs_review: bool = False


class ExtractionUnit(BaseModel):
    name: str
    topics: List[ExtractionTopic]


class ExtractionEvent(BaseModel):
    title: str
    date: Optional[str] = None  # YYYY-MM-DD
    type: Literal["exam", "assignment", "holiday", "other"]
    source_pages: List[int]
    confidence: float = Field(ge=0, le=1)


class ExtractionSubject(BaseModel):
    name: str
    code: Optional[str] = None


class ExtractionResult(BaseModel):
    subject: ExtractionSubject
    units: List[ExtractionUnit]
    events: List[ExtractionEvent]
    uncertainties: List[str]


class DocumentReviewRequest(BaseModel):
    confirmed_subject: ExtractionSubject
    confirmed_units: List[ExtractionUnit]
    confirmed_events: List[ExtractionEvent]