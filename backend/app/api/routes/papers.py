"""Past papers and PYQ Heatmap routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID

from app.core.security import get_current_user_id
from app.services.paper_analysis_service import (
    upload_past_paper,
    generate_heatmap,
    get_pyq_weights_for_subject,
)
from app.schemas.panic_mode import (
    PastPaperUpload,
    PYQHeatmapResponse,
)

router = APIRouter()


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_paper(
    paper: PastPaperUpload,
    user_id: str = Depends(get_current_user_id),
):
    """Upload a past paper for analysis."""
    # This would integrate with document upload
    # For now, return placeholder
    document_id = await upload_past_paper(UUID(user_id), paper)
    return {"document_id": document_id, "message": "Paper uploaded for processing"}


@router.get("/heatmap/{subject_id}", response_model=PYQHeatmapResponse)
async def get_heatmap(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get PYQ heatmap for a subject."""
    return await generate_heatmap(UUID(user_id), UUID(subject_id))


@router.get("/weights/{subject_id}")
async def get_pyq_weights(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get PYQ weights for Panic Mode."""
    weights = await get_pyq_weights_for_subject(UUID(user_id), UUID(subject_id))
    return {"weights": weights}