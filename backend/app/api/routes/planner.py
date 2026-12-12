"""Planner routes for events, tasks, and plan generation."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction
from app.core.security import get_current_user_id
from app.services.planner_service import (
    create_event,
    get_events,
    update_event,
    delete_event,
    create_task,
    get_tasks,
    update_task,
    delete_task,
    generate_study_plan,
    load_pyq_weights,
    replan_remaining,
)
from app.services.risk_service import get_dashboard_risk_summary
from app.schemas.planner import (
    AcademicEventCreate,
    AcademicEventUpdate,
    AcademicEventResponse,
    StudyTaskCreate,
    StudyTaskUpdate,
    StudyTaskResponse,
    PlanGenerationRequest,
    PlanGenerationResponse,
    ReplanRequest,
)

router = APIRouter()


# Events
@router.post("/events", response_model=AcademicEventResponse, status_code=status.HTTP_201_CREATED)
async def create_academic_event(
    event: AcademicEventCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Create an academic event."""
    return await create_event(event, UUID(user_id))


@router.get("/events", response_model=List[AcademicEventResponse])
async def list_academic_events(
    subject_id: str = None,
    user_id: str = Depends(get_current_user_id),
):
    """List academic events."""
    return await get_events(UUID(user_id), UUID(subject_id) if subject_id else None)


@router.get("/events/{event_id}", response_model=AcademicEventResponse)
async def get_academic_event(
    event_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get an academic event by ID."""
    async with get_db_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM academic_events WHERE id = $1 AND user_id = $2",
            UUID(event_id), UUID(user_id)
        )
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )
        return AcademicEventResponse(**dict(row))


@router.patch("/events/{event_id}", response_model=AcademicEventResponse)
async def update_academic_event(
    event_id: str,
    update: AcademicEventUpdate,
    user_id: str = Depends(get_current_user_id),
):
    """Update an academic event."""
    update_data = update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )

    result = await update_event(UUID(event_id), UUID(user_id), update_data)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    return result


@router.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_academic_event(
    event_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Delete an academic event."""
    success = await delete_event(UUID(event_id), UUID(user_id))
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )


# Tasks
@router.post("/tasks", response_model=StudyTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_study_task(
    task: StudyTaskCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Create a study task."""
    return await create_task(task, UUID(user_id))


@router.get("/tasks", response_model=List[StudyTaskResponse])
async def list_study_tasks(
    subject_id: str = None,
    user_id: str = Depends(get_current_user_id),
):
    """List study tasks."""
    return await get_tasks(UUID(user_id), UUID(subject_id) if subject_id else None)


@router.get("/tasks/{task_id}", response_model=StudyTaskResponse)
async def get_study_task(
    task_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get a study task by ID."""
    async with get_db_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM study_tasks WHERE id = $1 AND user_id = $2",
            UUID(task_id), UUID(user_id)
        )
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found",
            )
        return StudyTaskResponse(**dict(row))


@router.patch("/tasks/{task_id}", response_model=StudyTaskResponse)
async def update_study_task(
    task_id: str,
    update: StudyTaskUpdate,
    user_id: str = Depends(get_current_user_id),
):
    """Update a study task."""
    update_data = update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )

    result = await update_task(UUID(task_id), UUID(user_id), update_data)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return result


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_study_task(
    task_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Delete a study task."""
    success = await delete_task(UUID(task_id), UUID(user_id))
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )


# Plan Generation
@router.post("/generate", response_model=PlanGenerationResponse)
async def generate_plan(
    request: PlanGenerationRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Generate a deterministic study plan (weighted by any uploaded PYQs)."""
    weights = await load_pyq_weights(UUID(user_id))
    return await generate_study_plan(UUID(user_id), request, pyq_weights=weights)


@router.post("/replan", response_model=PlanGenerationResponse)
async def replan(
    request: ReplanRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Regenerate plan for remaining tasks."""
    return await replan_remaining(UUID(user_id), request.reason)


# Risk
@router.get("/risk", response_model=List[dict])
async def get_risk_summary(
    user_id: str = Depends(get_current_user_id),
):
    """Get risk summary for all subjects."""
    return await get_dashboard_risk_summary(UUID(user_id))