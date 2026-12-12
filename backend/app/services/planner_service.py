"""Planner service for study plan generation and management."""

from datetime import datetime, date, time, timedelta
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction
from app.core.logging import get_logger
from app.schemas.planner import (
    AcademicEventBase,
    AcademicEventResponse,
    StudyTaskBase,
    StudyTaskResponse,
    PlannerConstraints,
    PlanGenerationRequest,
    PlanGenerationResponse,
    ReplanRequest,
)

logger = get_logger(__name__)


async def create_event(event_data: AcademicEventBase, user_id: UUID) -> AcademicEventResponse:
    """Create an academic event."""
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO academic_events (user_id, subject_id, title, event_type, date, start_time, end_time, description, source_document_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
            """,
            user_id,
            event_data.subject_id,
            event_data.title,
            event_data.event_type,
            event_data.date,
            event_data.start_time,
            event_data.end_time,
            event_data.description,
            event_data.source_document_id,
        )
        return AcademicEventResponse(**dict(row))


async def get_events(user_id: UUID, subject_id: Optional[UUID] = None) -> List[AcademicEventResponse]:
    """Get academic events for a user."""
    async with get_db_connection() as conn:
        if subject_id:
            rows = await conn.fetch(
                "SELECT * FROM academic_events WHERE user_id = $1 AND subject_id = $2 ORDER BY date",
                user_id, subject_id
            )
        else:
            rows = await conn.fetch(
                "SELECT * FROM academic_events WHERE user_id = $1 ORDER BY date",
                user_id
            )
        return [AcademicEventResponse(**dict(row)) for row in rows]


async def update_event(event_id: UUID, user_id: UUID, update_data: dict) -> AcademicEventResponse | None:
    """Update an academic event."""
    async with get_db_transaction() as conn:
        set_clause = ", ".join([f"{k} = ${i+3}" for i, k in enumerate(update_data.keys())])
        values = list(update_data.values())
        row = await conn.fetchrow(
            f"UPDATE academic_events SET {set_clause}, updated_at = NOW() WHERE id = $1 AND user_id = $2 RETURNING *",
            event_id, user_id, *values
        )
        return AcademicEventResponse(**dict(row)) if row else None


async def delete_event(event_id: UUID, user_id: UUID) -> bool:
    """Delete an academic event."""
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "DELETE FROM academic_events WHERE id = $1 AND user_id = $2",
            event_id, user_id
        )
        return result == "DELETE 1"


async def create_task(task_data: StudyTaskBase, user_id: UUID) -> StudyTaskResponse:
    """Create a study task."""
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO study_tasks (user_id, subject_id, topic_id, title, start_at, end_at, duration_hours, priority, reason, status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING *
            """,
            user_id,
            task_data.subject_id,
            task_data.topic_id,
            task_data.title,
            task_data.start_at,
            task_data.end_at,
            task_data.duration_hours,
            task_data.priority,
            task_data.reason,
            task_data.status,
        )
        return StudyTaskResponse(**dict(row))


async def get_tasks(user_id: UUID, subject_id: Optional[UUID] = None) -> List[StudyTaskResponse]:
    """Get study tasks for a user."""
    async with get_db_connection() as conn:
        if subject_id:
            rows = await conn.fetch(
                "SELECT * FROM study_tasks WHERE user_id = $1 AND subject_id = $2 ORDER BY start_at",
                user_id, subject_id
            )
        else:
            rows = await conn.fetch(
                "SELECT * FROM study_tasks WHERE user_id = $1 ORDER BY start_at",
                user_id
            )
        return [StudyTaskResponse(**dict(row)) for row in rows]


async def update_task(task_id: UUID, user_id: UUID, update_data: dict) -> StudyTaskResponse | None:
    """Update a study task."""
    async with get_db_transaction() as conn:
        set_clause = ", ".join([f"{k} = ${i+3}" for i, k in enumerate(update_data.keys())])
        values = list(update_data.values())
        row = await conn.fetchrow(
            f"UPDATE study_tasks SET {set_clause}, updated_at = NOW() WHERE id = $1 AND user_id = $2 RETURNING *",
            task_id, user_id, *values
        )
        return StudyTaskResponse(**dict(row)) if row else None


async def delete_task(task_id: UUID, user_id: UUID) -> bool:
    """Delete a study task."""
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "DELETE FROM study_tasks WHERE id = $1 AND user_id = $2",
            task_id, user_id
        )
        return result == "DELETE 1"


async def get_confirmed_topics(user_id: UUID, subject_ids: List[UUID]) -> List[dict]:
    """Get confirmed topics for planning."""
    async with get_db_connection() as conn:
        placeholders = ", ".join([f"${i+2}" for i in range(len(subject_ids))])
        rows = await conn.fetch(
            f"""
            SELECT t.*, s.name as subject_name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.id
            WHERE t.user_id = $1 AND t.is_confirmed = true AND t.subject_id IN ({placeholders})
            ORDER BY t.subject_id, t.order_index
            """,
            user_id, *subject_ids
        )
        return [dict(row) for row in rows]


async def generate_study_plan(
    user_id: UUID,
    request: PlanGenerationRequest,
) -> PlanGenerationResponse:
    """Generate a deterministic study plan based on constraints."""
    # Get confirmed topics
    topics = await get_confirmed_topics(user_id, request.subject_ids)

    # Get events for deadline awareness
    events = await get_events(user_id)

    # Get existing tasks if not regenerating all
    existing_tasks = []
    if request.regenerate_only_remaining:
        existing_tasks = await get_tasks(user_id)

    # Build plan using deterministic algorithm
    tasks = _build_deterministic_plan(
        topics=topics,
        events=events,
        constraints=request.constraints,
        existing_tasks=existing_tasks,
        semester_start=request.constraints.semester_start,
        semester_end=request.constraints.semester_end,
    )

    # Save tasks
    saved_tasks = []
    async with get_db_transaction() as conn:
        for task in tasks:
            row = await conn.fetchrow(
                """
                INSERT INTO study_tasks (user_id, subject_id, topic_id, title, start_at, end_at, duration_hours, priority, reason, status)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'planned')
                RETURNING *
                """,
                user_id,
                task["subject_id"],
                task.get("topic_id"),
                task["title"],
                task["start_at"],
                task["end_at"],
                task["duration_hours"],
                task["priority"],
                task["reason"],
            )
            saved_tasks.append(StudyTaskResponse(**dict(row)))

    return PlanGenerationResponse(
        tasks=saved_tasks,
        conflicts=[],
        warnings=[],
    )


def _build_deterministic_plan(
    topics: List[dict],
    events: List[AcademicEventResponse],
    constraints: PlannerConstraints,
    existing_tasks: List[StudyTaskResponse],
    semester_start: date,
    semester_end: date,
) -> List[dict]:
    """Build a deterministic study plan."""
    # This is a simplified implementation - the real one would be more complex
    tasks = []
    current_date = semester_start

    # Calculate available days
    available_days = []
    while current_date <= semester_end:
        weekday = current_date.weekday()  # 0=Monday
        weekday_name = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][weekday]
        hours = constraints.daily_hours.get(weekday_name, 0)
        if hours > 0:
            available_days.append({"date": current_date, "hours": hours})
        current_date += timedelta(days=1)

    # Sort topics by priority (exam proximity, estimated hours)
    # For now, simple round-robin
    task_id = 0
    for day in available_days:
        remaining_hours = day["hours"]
        for topic in topics:
            if remaining_hours <= 0:
                break
            est_hours = topic.get("estimated_hours", 2)
            allocate = min(est_hours, remaining_hours)
            if allocate >= 0.5:  # minimum session
                start_dt = datetime.combine(day["date"], time(9, 0))
                end_dt = start_dt + timedelta(hours=allocate)
                tasks.append({
                    "subject_id": topic["subject_id"],
                    "topic_id": topic["id"],
                    "title": f"Study: {topic['name']}",
                    "start_at": start_dt,
                    "end_at": end_dt,
                    "duration_hours": allocate,
                    "priority": 50,
                    "reason": f"Allocated {allocate}h for {topic['name']}",
                })
                remaining_hours -= allocate
                task_id += 1

    return tasks


async def replan_remaining(user_id: UUID, reason: str) -> PlanGenerationResponse:
    """Regenerate plan for remaining (non-completed) tasks."""
    # Get incomplete tasks
    async with get_db_connection() as conn:
        incomplete_tasks = await conn.fetch(
            "SELECT * FROM study_tasks WHERE user_id = $1 AND status != 'completed' ORDER BY start_at",
            user_id
        )

    # Get subject IDs from incomplete tasks
    subject_ids = list(set([t["subject_id"] for t in incomplete_tasks]))

    # Delete incomplete tasks
    async with get_db_transaction() as conn:
        await conn.execute(
            "DELETE FROM study_tasks WHERE user_id = $1 AND status != 'completed'",
            user_id
        )

    # Regenerate
    # This would need constraints from user profile/settings
    # For now, return empty - real implementation would fetch constraints
    return PlanGenerationResponse(tasks=[], conflicts=[], warnings=[f"Replanned due to: {reason}"])