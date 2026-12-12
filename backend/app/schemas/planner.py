"""Planner, events, and tasks schemas."""

from datetime import datetime, date, time
from typing import Optional, List, Literal
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class AcademicEventBase(BaseModel):
    subject_id: UUID
    title: str = Field(min_length=1, max_length=300)
    event_type: Literal["exam", "assignment", "holiday", "other"]
    date: date
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    description: Optional[str] = None
    source_document_id: Optional[UUID] = None


class AcademicEventCreate(AcademicEventBase):
    pass


class AcademicEventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    event_type: Optional[Literal["exam", "assignment", "holiday", "other"]] = None
    date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    description: Optional[str] = None


class AcademicEventResponse(AcademicEventBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StudyTaskBase(BaseModel):
    subject_id: UUID
    topic_id: Optional[UUID] = None
    title: str = Field(min_length=1, max_length=300)
    start_at: datetime
    end_at: datetime
    duration_hours: float = Field(gt=0)
    priority: int = Field(default=0, ge=0, le=100)
    reason: Optional[str] = None
    status: Literal["planned", "in_progress", "completed", "skipped"] = "planned"


class StudyTaskCreate(StudyTaskBase):
    pass


class StudyTaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    start_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    duration_hours: Optional[float] = Field(default=None, gt=0)
    priority: Optional[int] = Field(default=None, ge=0, le=100)
    reason: Optional[str] = None
    status: Optional[Literal["planned", "in_progress", "completed", "skipped"]] = None


class StudyTaskResponse(StudyTaskBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlannerConstraints(BaseModel):
    daily_hours: dict[str, float]  # weekday -> hours
    preferred_windows: List[dict]  # [{"start": "HH:MM", "end": "HH:MM", "days": [0-6]}]
    semester_start: date
    semester_end: date
    existing_commitments: List[dict] = []


class PlanGenerationRequest(BaseModel):
    constraints: PlannerConstraints
    subject_ids: List[UUID]
    regenerate_only_remaining: bool = True


class PlanGenerationResponse(BaseModel):
    tasks: List[StudyTaskResponse]
    conflicts: List[dict] = []
    warnings: List[str] = []


class ReplanRequest(BaseModel):
    reason: str
    preserve_completed: bool = True