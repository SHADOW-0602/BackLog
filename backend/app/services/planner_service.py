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

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
DEFAULT_SESSION_HOURS = 2.0


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

async def create_event(event_data: AcademicEventBase, user_id: UUID) -> AcademicEventResponse:
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO academic_events (user_id, subject_id, title, event_type, date, start_time, end_time, description, source_document_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
            """,
            user_id, event_data.subject_id, event_data.title, event_data.event_type,
            event_data.date, event_data.start_time, event_data.end_time,
            event_data.description, event_data.source_document_id,
        )
        return AcademicEventResponse(**dict(row))


async def get_events(user_id: UUID, subject_id: Optional[UUID] = None) -> List[AcademicEventResponse]:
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
    async with get_db_transaction() as conn:
        set_clause = ", ".join([f"{k} = ${i+3}" for i, k in enumerate(update_data.keys())])
        values = list(update_data.values())
        row = await conn.fetchrow(
            f"UPDATE academic_events SET {set_clause}, updated_at = NOW() WHERE id = $1 AND user_id = $2 RETURNING *",
            event_id, user_id, *values
        )
        return AcademicEventResponse(**dict(row)) if row else None


async def delete_event(event_id: UUID, user_id: UUID) -> bool:
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "DELETE FROM academic_events WHERE id = $1 AND user_id = $2",
            event_id, user_id
        )
        return result == "DELETE 1"


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

async def create_task(task_data: StudyTaskBase, user_id: UUID) -> StudyTaskResponse:
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO study_tasks (user_id, subject_id, topic_id, title, start_at, end_at, duration_hours, priority, reason, status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING *
            """,
            user_id, task_data.subject_id, task_data.topic_id, task_data.title,
            task_data.start_at, task_data.end_at, task_data.duration_hours,
            task_data.priority, task_data.reason, task_data.status,
        )
        return StudyTaskResponse(**dict(row))


async def get_tasks(user_id: UUID, subject_id: Optional[UUID] = None) -> List[StudyTaskResponse]:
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
    async with get_db_transaction() as conn:
        set_clause = ", ".join([f"{k} = ${i+3}" for i, k in enumerate(update_data.keys())])
        values = list(update_data.values())
        row = await conn.fetchrow(
            f"UPDATE study_tasks SET {set_clause}, updated_at = NOW() WHERE id = $1 AND user_id = $2 RETURNING *",
            task_id, user_id, *values
        )
        return StudyTaskResponse(**dict(row)) if row else None


async def delete_task(task_id: UUID, user_id: UUID) -> bool:
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "DELETE FROM study_tasks WHERE id = $1 AND user_id = $2",
            task_id, user_id
        )
        return result == "DELETE 1"


async def get_confirmed_topics(user_id: UUID, subject_ids: List[UUID]) -> List[dict]:
    """Confirmed topics (with subject name) that are candidates for planning."""
    if not subject_ids:
        return []
    async with get_db_connection() as conn:
        placeholders = ", ".join([f"${i+2}" for i in range(len(subject_ids))])
        rows = await conn.fetch(
            f"""
            SELECT t.id, t.subject_id, t.unit, t.name, t.estimated_hours,
                   t.order_index, s.name AS subject_name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.id
            WHERE t.user_id = $1 AND t.is_confirmed = true AND t.subject_id IN ({placeholders})
            ORDER BY t.subject_id, t.order_index
            """,
            user_id, *subject_ids
        )
        return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Deterministic planner
# ---------------------------------------------------------------------------

def _as_date(value) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _day_capacity(constraints: PlannerConstraints, start: date, end: date) -> List[dict]:
    """Available hours per calendar day, derived from the stated availability."""
    capacity: List[dict] = []
    cursor = start
    while cursor <= end:
        hours = float((constraints.daily_hours or {}).get(WEEKDAYS[cursor.weekday()], 0) or 0)
        if hours > 0:
            capacity.append({"date": cursor, "left": hours, "cap": hours})
        cursor += timedelta(days=1)
    return capacity


def _next_deadlines(events: List[AcademicEventResponse]) -> dict:
    """Nearest upcoming deadline per subject id."""
    out: dict = {}
    for e in events if isinstance(events, list) else []:
        sid = e.get("subject_id") if isinstance(e, dict) else e.subject_id
        d = _as_date(e.get("date") if isinstance(e, dict) else e.date)
        if not sid or not d:
            continue
        cur = out.get(str(sid))
        if cur is None or d < cur:
            out[str(sid)] = d
    return out


def _urgency(topic: dict, deadlines: dict, today: date) -> float:
    """1.0 when nothing is near, rising as the subject's exam approaches."""
    d = deadlines.get(str(topic.get("subject_id")))
    if not d:
        return 1.0
    days = (d - today).days
    if days <= 0:
        return 4.0
    return max(0.5, min(4.0, 14.0 / days))


def _build_deterministic_plan(
    topics: List[dict],
    events: List[AcademicEventResponse],
    constraints: PlannerConstraints,
    semester_start: date,
    semester_end: date,
    pyq_weights: dict | None = None,
) -> tuple[List[dict], List[str]]:
    """Allocate confirmed topics across available capacity. No overlaps by construction.

    Ordering: PYQ weight x deadline urgency (descending); each topic keeps getting
    time until its estimated hours are used, then the next topic is picked up.
    """
    warnings: List[str] = []
    weights = pyq_weights or {}

    queue: List[dict] = []
    for t in topics:
        est = float(t.get("estimated_hours") or 0)
        if est <= 0:
            est = DEFAULT_SESSION_HOURS
        queue.append({
            "topic": t,
            "remaining": est,
            "estimated": est,
            "weight": float(weights.get(str(t.get("id")), 1.0) or 1.0),
        })

    if not queue:
        return [], ["No confirmed topics to plan"]

    deadlines = _next_deadlines(events)
    start = _as_date(semester_start) or date.today()
    end = _as_date(semester_end) or (start + timedelta(days=90))
    capacity = _day_capacity(constraints, start, end)

    if not capacity:
        return [], ["No availability provided — add daily hours to generate a plan"]

    queue.sort(key=lambda i: -(i["weight"] * _urgency(i["topic"], deadlines, start)))

    tasks: List[dict] = []
    for day in capacity:
        if day["left"] <= 0:
            continue
        for item in queue:
            if item["remaining"] <= 0 or day["left"] <= 0:
                continue
            take = min(item["remaining"], day["left"])
            if take < 0.5:
                continue
            topic = item["topic"]
            urgency = _urgency(topic, deadlines, day["date"])
            priority = int(min(100, round(40 * urgency * max(1.0, item["weight"]))))
            reason = f"{take:g}h of ~{item['estimated']:g}h"
            if item["weight"] > 1.0:
                reason += f"; PYQ weight {item['weight']:.1f}x"
            if urgency > 1.5:
                reason += "; deadline approaching"
            start_at = datetime.combine(day["date"], time(9, 0)) + timedelta(
                hours=day["cap"] - day["left"]
            )
            tasks.append({
                "subject_id": topic["subject_id"],
                "topic_id": topic.get("id"),
                "title": f"Study: {topic['name']}",
                "start_at": start_at,
                "end_at": start_at + timedelta(hours=take),
                "duration_hours": take,
                "priority": priority,
                "reason": reason,
            })
            item["remaining"] -= take
            day["left"] -= take

    unplaced = [i["topic"]["name"] for i in queue if i["remaining"] > 0.05]
    if unplaced:
        warnings.append(
            f"Not enough capacity for {len(unplaced)} topic(s): {', '.join(unplaced[:5])}"
        )
    return tasks, warnings


def _detect_conflicts(planned: List[dict], existing: List) -> List[dict]:
    """Report overlapping sessions. The planner never emits these — defensive only."""
    items = [(p["start_at"], p["end_at"], p["title"]) for p in planned]
    for e in existing:
        s = e.get("start_at") if isinstance(e, dict) else getattr(e, "start_at", None)
        f = e.get("end_at") if isinstance(e, dict) else getattr(e, "end_at", None)
        t = e.get("title") if isinstance(e, dict) else getattr(e, "title", "")
        if s and f:
            items.append((s, f, t))
    items.sort(key=lambda x: x[0])
    conflicts: List[dict] = []
    for (s1, e1, t1), (s2, e2, t2) in zip(items, items[1:]):
        if s2 < e1:
            conflicts.append({
                "a": {"start": s1.isoformat(), "end": e1.isoformat(), "title": t1},
                "b": {"start": s2.isoformat(), "end": e2.isoformat(), "title": t2},
            })
    return conflicts


async def _persist_tasks(user_id: UUID, tasks: List[dict]) -> List[StudyTaskResponse]:
    saved: List[StudyTaskResponse] = []
    async with get_db_transaction() as conn:
        for task in tasks:
            row = await conn.fetchrow(
                """
                INSERT INTO study_tasks
                    (user_id, subject_id, topic_id, title, start_at, end_at,
                     duration_hours, priority, reason, status)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'planned')
                RETURNING *
                """,
                user_id, task["subject_id"], task.get("topic_id"), task["title"],
                task["start_at"], task["end_at"], task["duration_hours"],
                task["priority"], task["reason"],
            )
            saved.append(StudyTaskResponse(**dict(row)))
    return saved


async def generate_study_plan(
    user_id: UUID,
    request: PlanGenerationRequest,
    pyq_weights: dict | None = None,
) -> PlanGenerationResponse:
    """Build a deterministic plan; completed work is never touched."""
    topics = await get_confirmed_topics(user_id, request.subject_ids)
    events = await get_events(user_id)
    existing = await get_tasks(user_id) if request.regenerate_only_remaining else []

    completed = [t for t in existing if t.status == "completed"]

    # Replace only the not-completed sessions.
    async with get_db_transaction() as conn:
        await conn.execute(
            "DELETE FROM study_tasks WHERE user_id = $1 AND status <> 'completed'", user_id
        )

    planned, warnings = _build_deterministic_plan(
        topics=topics,
        events=events,
        constraints=request.constraints,
        semester_start=request.constraints.semester_start,
        semester_end=request.constraints.semester_end,
        pyq_weights=pyq_weights or {},
    )

    conflicts = _detect_conflicts(planned, completed)
    saved = await _persist_tasks(user_id, planned)

    return PlanGenerationResponse(
        tasks=saved,
        conflicts=conflicts,
        warnings=warnings + [
            f"Generated {len(saved)} session(s); {len(completed)} completed preserved"
        ],
    )


async def load_pyq_weights(user_id: UUID) -> dict:
    """PYQ marks weightage per topic, so the planner prioritises what is examined."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT pt.topic_id, sum(pt.marks)::float AS marks
            FROM paper_topics pt
            WHERE pt.user_id = $1
            GROUP BY pt.topic_id
            """, user_id,
        )
    if not rows:
        return {}
    top = max(r["marks"] for r in rows) or 1.0
    return {str(r["topic_id"]): round(1.0 + (r["marks"] / top), 3) for r in rows}


async def replan_remaining(user_id: UUID, reason: str) -> PlanGenerationResponse:
    """Regenerate only the not-completed sessions, preserving completed work."""
    async with get_db_connection() as conn:
        subject_ids = [
            r["subject_id"] for r in await conn.fetch(
                "SELECT DISTINCT subject_id FROM study_tasks WHERE user_id = $1 AND status <> 'completed'",
                user_id,
            )
        ]
        done = await conn.fetchval(
            "SELECT count(*) FROM study_tasks WHERE user_id = $1 AND status = 'completed'",
            user_id,
        )

    async with get_db_transaction() as conn:
        await conn.execute(
            "DELETE FROM study_tasks WHERE user_id = $1 AND status <> 'completed'", user_id
        )

    if not subject_ids:
        return PlanGenerationResponse(
            tasks=[], conflicts=[],
            warnings=[f"Replanned due to: {reason}", f"{done} completed session(s) preserved"],
        )

    constraints = await _default_constraints(user_id)
    planned, warnings = _build_deterministic_plan(
        topics=await get_confirmed_topics(user_id, subject_ids),
        events=await get_events(user_id),
        constraints=constraints,
        semester_start=constraints.semester_start,
        semester_end=constraints.semester_end,
        pyq_weights=await load_pyq_weights(user_id),
    )

    saved = await _persist_tasks(user_id, planned)
    return PlanGenerationResponse(
        tasks=saved,
        conflicts=_detect_conflicts(planned, []),
        warnings=warnings + [
            f"Replanned due to: {reason}",
            f"{done} completed session(s) preserved",
        ],
    )


async def _default_constraints(user_id: UUID) -> PlannerConstraints:
    """Fallback availability for a replan when the caller supplies none.

    Uses the profile's daily study hours across weekdays, and a horizon that
    reaches three months out.
    """
    async with get_db_connection() as conn:
        profile = await conn.fetchrow(
            "SELECT daily_study_hours FROM profiles WHERE id = $1", user_id
        )
        soonest = await conn.fetchval(
            """
            SELECT min(date) FROM academic_events
            WHERE user_id = $1 AND date >= CURRENT_DATE
            """, user_id,
        )

    hours = float(profile["daily_study_hours"] if profile and profile["daily_study_hours"] else 3.0)
    today = date.today()
    horizon = _as_date(soonest) or today + timedelta(days=90)
    return PlannerConstraints(
        daily_hours={d: hours for d in WEEKDAYS[:5]},
        preferred_windows=[{"start": "09:00", "end": "13:00", "days": [0, 1, 2, 3, 4]}],
        semester_start=today,
        semester_end=horizon,
        existing_commitments=[],
    )