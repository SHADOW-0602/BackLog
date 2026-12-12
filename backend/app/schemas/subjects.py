"""Subject and topic schemas."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class SubjectBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: Optional[str] = Field(default=None, max_length=20)
    semester: Optional[str] = None
    credits: Optional[int] = None


class SubjectCreate(SubjectBase):
    pass


class SubjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    code: Optional[str] = Field(default=None, max_length=20)
    semester: Optional[str] = None
    credits: Optional[int] = None
    is_active: Optional[bool] = None


class SubjectResponse(SubjectBase):
    id: UUID
    user_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopicBase(BaseModel):
    subject_id: UUID
    unit: str
    name: str = Field(min_length=1, max_length=300)
    source_pages: List[int] = []
    estimated_hours: Optional[float] = None
    order_index: int = 0


class TopicCreate(TopicBase):
    pass


class TopicUpdate(BaseModel):
    unit: Optional[str] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=300)
    source_pages: Optional[List[int]] = None
    estimated_hours: Optional[float] = None
    order_index: Optional[int] = None
    is_confirmed: Optional[bool] = None


class TopicResponse(TopicBase):
    id: UUID
    is_confirmed: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UnitWithTopics(BaseModel):
    unit: str
    topics: List[TopicResponse]