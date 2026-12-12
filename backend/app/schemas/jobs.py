"""Processing job schemas."""

from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class ProcessingJobBase(BaseModel):
    user_id: UUID
    document_id: UUID
    job_type: Literal["ingestion", "extraction", "embedding", "replan", "pyq_analysis"]
    idempotency_key: str


class ProcessingJobCreate(ProcessingJobBase):
    payload: dict = {}


class ProcessingJobUpdate(BaseModel):
    status: Optional[Literal["queued", "processing", "review_required", "completed", "failed"]] = None
    progress: Optional[int] = Field(default=None, ge=0, le=100)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: Optional[int] = None
    result: Optional[dict] = None


class ProcessingJobResponse(ProcessingJobBase):
    id: UUID
    status: Literal["queued", "processing", "review_required", "completed", "failed"]
    progress: int
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int
    result: Optional[dict] = None
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)