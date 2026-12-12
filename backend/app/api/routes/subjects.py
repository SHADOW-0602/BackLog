"""Subjects and topics routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction
from app.core.security import get_current_user_id
from app.schemas.subjects import (
    SubjectCreate,
    SubjectUpdate,
    SubjectResponse,
    TopicCreate,
    TopicUpdate,
    TopicResponse,
    UnitWithTopics,
)

router = APIRouter()


@router.post("", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
async def create_subject(
    subject: SubjectCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Create a new subject."""
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO subjects (user_id, name, code, semester, credits)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING *
            """,
            UUID(user_id),
            subject.name,
            subject.code,
            subject.semester,
            subject.credits,
        )
        return SubjectResponse(**dict(row))


@router.get("", response_model=List[SubjectResponse])
async def list_subjects(
    user_id: str = Depends(get_current_user_id),
):
    """List all subjects for the current user."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT * FROM subjects WHERE user_id = $1 AND is_active = true ORDER BY created_at",
            UUID(user_id)
        )
        return [SubjectResponse(**dict(row)) for row in rows]


@router.get("/{subject_id}", response_model=SubjectResponse)
async def get_subject(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get a subject by ID."""
    async with get_db_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM subjects WHERE id = $1 AND user_id = $2",
            UUID(subject_id), UUID(user_id)
        )
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found",
            )
        return SubjectResponse(**dict(row))


@router.patch("/{subject_id}", response_model=SubjectResponse)
async def update_subject(
    subject_id: str,
    update: SubjectUpdate,
    user_id: str = Depends(get_current_user_id),
):
    """Update a subject."""
    update_data = update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )

    async with get_db_transaction() as conn:
        set_clause = ", ".join([f"{k} = ${i+3}" for i, k in enumerate(update_data.keys())])
        values = list(update_data.values())
        row = await conn.fetchrow(
            f"UPDATE subjects SET {set_clause}, updated_at = NOW() WHERE id = $1 AND user_id = $2 RETURNING *",
            UUID(subject_id), UUID(user_id), *values
        )
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found",
            )
        return SubjectResponse(**dict(row))


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Soft delete a subject."""
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "UPDATE subjects SET is_active = false, updated_at = NOW() WHERE id = $1 AND user_id = $2",
            UUID(subject_id), UUID(user_id)
        )
        if result == "UPDATE 0":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found",
            )


# Topics
@router.post("/{subject_id}/topics", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
async def create_topic(
    subject_id: str,
    topic: TopicCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Create a topic for a subject."""
    # Verify subject ownership
    async with get_db_connection() as conn:
        subject = await conn.fetchrow(
            "SELECT id FROM subjects WHERE id = $1 AND user_id = $2",
            UUID(subject_id), UUID(user_id)
        )
        if not subject:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subject not found",
            )

    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO topics (user_id, subject_id, unit, name, source_pages, estimated_hours, order_index)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING *
            """,
            UUID(user_id),
            UUID(subject_id),
            topic.unit,
            topic.name,
            topic.source_pages,
            topic.estimated_hours,
            topic.order_index,
        )
        return TopicResponse(**dict(row))


@router.get("/{subject_id}/topics", response_model=List[TopicResponse])
async def list_topics(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """List all topics for a subject."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT * FROM topics WHERE subject_id = $1 AND user_id = $2 ORDER BY order_index",
            UUID(subject_id), UUID(user_id)
        )
        return [TopicResponse(**dict(row)) for row in rows]


@router.get("/{subject_id}/units", response_model=List[UnitWithTopics])
async def get_units_with_topics(
    subject_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get units with their topics grouped."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT * FROM topics WHERE subject_id = $1 AND user_id = $2 ORDER BY unit, order_index",
            UUID(subject_id), UUID(user_id)
        )

    units = {}
    for row in rows:
        unit = row["unit"]
        if unit not in units:
            units[unit] = []
        units[unit].append(TopicResponse(**dict(row)))

    return [UnitWithTopics(unit=unit, topics=topics) for unit, topics in units.items()]


@router.patch("/topics/{topic_id}", response_model=TopicResponse)
async def update_topic(
    topic_id: str,
    update: TopicUpdate,
    user_id: str = Depends(get_current_user_id),
):
    """Update a topic."""
    update_data = update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )

    async with get_db_transaction() as conn:
        set_clause = ", ".join([f"{k} = ${i+3}" for i, k in enumerate(update_data.keys())])
        values = list(update_data.values())
        row = await conn.fetchrow(
            f"UPDATE topics SET {set_clause}, updated_at = NOW() WHERE id = $1 AND user_id = $2 RETURNING *",
            UUID(topic_id), UUID(user_id), *values
        )
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Topic not found",
            )
        return TopicResponse(**dict(row))


@router.delete("/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_topic(
    topic_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Delete a topic."""
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "DELETE FROM topics WHERE id = $1 AND user_id = $2",
            UUID(topic_id), UUID(user_id)
        )
        if result == "DELETE 0":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Topic not found",
            )