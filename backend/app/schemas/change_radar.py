"""Change Radar schemas."""

import json
from datetime import date, datetime
from typing import Optional, List, Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator
from uuid import UUID


class ParsedChange(BaseModel):
    type: Literal["reschedule", "cancel", "new_event", "syllabus_change"]
    subject_hint: str
    event_hint: str
    old_date: Optional[date] = None
    new_date: Optional[date] = None
    confidence: float = Field(ge=0, le=1)
    source_quote: str


class NoticeParseResult(BaseModel):
    changes: List[ParsedChange]
    uncertainties: List[str]


class MatchedChange(BaseModel):
    parsed_change: ParsedChange
    matched_event_id: Optional[UUID] = None
    match_confidence: float = Field(ge=0, le=1)
    status: Literal["matched", "needs_confirmation", "no_match"]


class ChangeProposal(BaseModel):
    id: UUID
    notice_text: str
    notice_hash: str
    proposed_changes: List[MatchedChange]
    status: Literal["pending", "approved", "rejected", "applied"]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("proposed_changes", mode="before")
    @classmethod
    def _parse_jsonb(cls, v):
        """asyncpg returns JSONB columns as a JSON string."""
        if isinstance(v, str):
            return json.loads(v)
        return v


class ChangeApprovalRequest(BaseModel):
    change_proposal_id: UUID
    approvals: List[dict]  # [{"parsed_change_index": int, "action": "approve|reject|edit", "edited_change": {...}}]


class ChangeLogEntry(BaseModel):
    id: UUID
    change_proposal_id: UUID
    event_id: Optional[UUID] = None
    field_changed: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    source_notice: str
    applied_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChangeRadarDiff(BaseModel):
    event_id: UUID
    event_title: str
    subject_name: str
    changes: List[dict]  # [{"field": "date", "old": "2026-11-14", "new": "2026-11-18"}]
    impact: dict  # {"conflicts": [...], "days_change": 4, "risk_level_change": "low->high"}