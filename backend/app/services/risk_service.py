"""Deterministic risk engine."""

from datetime import date, datetime, timedelta
from typing import List, Optional
from uuid import UUID
from enum import Enum

from app.core.database import get_db_connection
from app.core.logging import get_logger
from app.schemas.planner import AcademicEventResponse, StudyTaskResponse

logger = get_logger(__name__)


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReasonCode(str, Enum):
    OVERDUE_ASSIGNMENT = "overdue_assignment"
    DEADLINE_APPROACHING = "deadline_approaching"
    WORKLOAD_EXCEEDS_CAPACITY = "workload_exceeds_available_capacity"
    INSUFFICIENT_STUDY_TIME = "insufficient_study_time"
    INCOMPLETE_PREREQUISITES = "incomplete_prerequisite_topics"


async def calculate_subject_risk(
    user_id: UUID,
    subject_id: UUID,
) -> dict:
    """Calculate risk for a specific subject."""
    async with get_db_connection() as conn:
        # Get upcoming events
        events = await conn.fetch(
            """
            SELECT * FROM academic_events
            WHERE user_id = $1 AND subject_id = $2 AND date >= CURRENT_DATE
            ORDER BY date
            """,
            user_id, subject_id
        )

        # Get incomplete tasks
        tasks = await conn.fetch(
            """
            SELECT * FROM study_tasks
            WHERE user_id = $1 AND subject_id = $2 AND status != 'completed'
            ORDER BY start_at
            """,
            user_id, subject_id
        )

        # Get topic progress
        topics = await conn.fetch(
            """
            SELECT * FROM topic_progress
            WHERE user_id = $1 AND subject_id = $2
            """,
            user_id, subject_id
        )

    risk_factors = []
    evidence = {}

    # Check overdue assignments
    overdue_events = [e for e in events if e["date"] < date.today() and e["event_type"] == "assignment"]
    if overdue_events:
        risk_factors.append(ReasonCode.OVERDUE_ASSIGNMENT)
        evidence["overdue_count"] = len(overdue_events)

    # Check approaching deadlines
    upcoming_exams = [e for e in events if e["event_type"] == "exam" and e["date"] <= date.today() + timedelta(days=7)]
    if upcoming_exams:
        risk_factors.append(ReasonCode.DEADLINE_APPROACHING)
        evidence["upcoming_exams"] = len(upcoming_exams)
        evidence["days_to_nearest_exam"] = min((e["date"] - date.today()).days for e in upcoming_exams)

    # Check workload vs capacity
    total_task_hours = sum(t["duration_hours"] for t in tasks)
    # This would need user's available hours - simplified for now
    if total_task_hours > 20:  # arbitrary threshold
        risk_factors.append(ReasonCode.WORKLOAD_EXCEEDS_CAPACITY)
        evidence["estimated_hours_required"] = total_task_hours

    # Check incomplete topics
    incomplete_topics = [t for t in topics if not t["is_completed"]]
    if len(incomplete_topics) > 5:
        risk_factors.append(ReasonCode.INSUFFICIENT_STUDY_TIME)
        evidence["incomplete_topics"] = len(incomplete_topics)

    # Determine overall risk level
    risk_level = _determine_risk_level(risk_factors, evidence)

    return {
        "subject_id": str(subject_id),
        "risk_level": risk_level.value,
        "reason_codes": [r.value for r in risk_factors],
        "evidence": evidence,
        "recommended_action": _get_recommendation(risk_factors),
    }


def _determine_risk_level(factors: List[ReasonCode], evidence: dict) -> RiskLevel:
    """Determine overall risk level from factors."""
    if ReasonCode.OVERDUE_ASSIGNMENT in factors:
        return RiskLevel.CRITICAL
    if ReasonCode.DEADLINE_APPROACHING in factors and evidence.get("days_to_nearest_exam", 99) <= 3:
        return RiskLevel.HIGH
    if ReasonCode.WORKLOAD_EXCEEDS_CAPACITY in factors:
        return RiskLevel.HIGH
    if len(factors) >= 2:
        return RiskLevel.MEDIUM
    if len(factors) == 1:
        return RiskLevel.LOW
    return RiskLevel.LOW


def _get_recommendation(factors: List[ReasonCode]) -> str:
    """Get recommended action based on risk factors."""
    if ReasonCode.OVERDUE_ASSIGNMENT in factors:
        return "Complete overdue assignments immediately. Contact professors if needed."
    if ReasonCode.DEADLINE_APPROACHING in factors:
        return "Prioritize exam preparation. Use Panic Mode for triage planning."
    if ReasonCode.WORKLOAD_EXCEEDS_CAPACITY in factors:
        return "Replan remaining topics. Consider reducing scope or increasing study hours."
    if ReasonCode.INSUFFICIENT_STUDY_TIME in factors:
        return "Increase daily study hours or focus on high-priority topics only."
    return "No immediate action required. Continue with current plan."


async def get_dashboard_risk_summary(user_id: UUID) -> List[dict]:
    """Get risk summary for all subjects."""
    async with get_db_connection() as conn:
        subjects = await conn.fetch(
            "SELECT id, name FROM subjects WHERE user_id = $1 AND is_active = true",
            user_id
        )

    results = []
    for subject in subjects:
        risk = await calculate_subject_risk(user_id, subject["id"])
        risk["subject_name"] = subject["name"]
        results.append(risk)

    return results