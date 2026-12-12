"""Past papers and PYQ Heatmap routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
from app.services.paper_analysis_service import (
    generate_heatmap,
    get_pyq_weights_for_subject,
    analyse_paper,
)

router = APIRouter()


@router.post("/{document_id}/analyse", status_code=status.HTTP_202_ACCEPTED)
async def analyse_uploaded_paper(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Extract questions from an uploaded past paper and map them to topics."""
    async with get_db_connection() as conn:
        doc = await conn.fetchrow(
            "SELECT id, subject_id, document_type FROM documents WHERE id = $1 AND user_id = $2",
            UUID(document_id), UUID(user_id),
        )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc["document_type"] != "past_paper":
        raise HTTPException(status_code=400, detail="Document is not a past paper")
    if not doc["subject_id"]:
        raise HTTPException(status_code=400, detail="Paper has no subject — re-upload with a subject")

    result = await analyse_paper(UUID(user_id), UUID(document_id), doc["subject_id"])
    return {"document_id": document_id, **result}


@router.get("/heatmap/{subject_id}")
async def get_heatmap(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """PYQ frequency and marks weightage for a subject."""
    return await generate_heatmap(UUID(user_id), UUID(subject_id))


@router.get("/weights/{subject_id}")
async def get_pyq_weights(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """topic_id -> weight, for feeding Panic Mode and the planner."""
    weights = await get_pyq_weights_for_subject(UUID(user_id), UUID(subject_id))
    return {"weights": weights}