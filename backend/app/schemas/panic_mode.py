"""Panic Mode and PYQ schemas."""

from datetime import date
from typing import Optional, List, Literal
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class TopicConfidence(BaseModel):
    topic_id: UUID
    confidence: int = Field(ge=0, le=2)  # 0=lost, 1=shaky, 2=confident
    estimated_hours: float = Field(gt=0)


class PanicModeRequest(BaseModel):
    exam_date: date
    daily_hours: dict[str, float]  # date string -> hours
    topics: List[TopicConfidence]
    pyq_weights: Optional[dict[str, float]] = None  # topic_id -> weight


class PanicModeBucket(BaseModel):
    label: Literal["must_do", "if_time", "skip"]
    topics: List[dict]  # topic_id, name, hours, reason
    total_hours: float


class PanicModeResponse(BaseModel):
    buckets: List[PanicModeBucket]
    total_available_hours: float
    total_required_hours: float
    rationale: str


class PastPaperQuestion(BaseModel):
    question_text: str
    marks: int
    year: int
    source_pages: List[int] = []


class PastPaperUpload(BaseModel):
    subject_id: UUID
    year: int
    questions: List[PastPaperQuestion]


class QuestionTopicMapping(BaseModel):
    question_id: str
    topic_id: UUID
    confidence: float = Field(ge=0, le=1)
    reasoning: str


class PYQHeatmapEntry(BaseModel):
    topic_id: UUID
    topic_name: str
    unit: str
    frequency: int
    total_marks: int
    weight: float


class PYQHeatmapResponse(BaseModel):
    subject_id: UUID
    papers_analyzed: int
    heatmap: List[PYQHeatmapEntry]