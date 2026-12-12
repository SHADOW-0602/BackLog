"""User profile schemas."""

from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID


class ProfileBase(BaseModel):
    university: Optional[str] = Field(default=None, max_length=200)
    semester: Optional[str] = Field(default=None, max_length=50)
    timezone: str = "Asia/Kolkata"
    language: Literal["en", "hi", "hinglish"] = "en"
    daily_study_hours: Optional[float] = Field(default=None, ge=0, le=24)


class ProfileCreate(ProfileBase):
    email: str
    full_name: Optional[str] = Field(default=None, max_length=200)


class ProfileUpdate(BaseModel):
    university: Optional[str] = Field(default=None, max_length=200)
    semester: Optional[str] = Field(default=None, max_length=50)
    timezone: Optional[str] = None
    language: Optional[Literal["en", "hi", "hinglish"]] = None
    daily_study_hours: Optional[float] = Field(default=None, ge=0, le=24)


class ProfileResponse(ProfileBase):
    id: UUID
    user_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)