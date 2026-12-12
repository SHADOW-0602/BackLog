"""Panic Mode routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID

from app.core.security import get_current_user_id
from app.services.panic_mode_service import (
    generate_panic_plan,
    get_topic_details_for_panic,
)
from app.schemas.panic_mode import (
    PanicModeRequest,
    PanicModeResponse,
)

router = APIRouter()


@router.post("/triage", response_model=PanicModeResponse)
async def generate_triage_plan(
    request: PanicModeRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Generate a deterministic triage plan for exam preparation."""
    return await generate_panic_plan(request)


@router.get("/topics/{subject_id}")
async def get_topics_for_panic(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get topic details needed for Panic Mode input."""
    return await get_topic_details_for_panic(UUID(user_id), UUID(subject_id))