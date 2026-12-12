"""Panic Mode deterministic triage engine."""

from datetime import date, timedelta
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db_connection
from app.core.logging import get_logger
from app.providers.factory import get_provider
from app.schemas.panic_mode import (
    PanicModeRequest,
    PanicModeResponse,
    PanicModeBucket,
    TopicConfidence,
)

logger = get_logger(__name__)


async def generate_panic_plan(request: PanicModeRequest) -> PanicModeResponse:
    """Generate a deterministic triage plan for exam preparation."""
    # Calculate total available hours
    total_available = sum(request.daily_hours.values())

    # Calculate priority score for each topic
    scored_topics = []
    for tc in request.topics:
        weight = request.pyq_weights.get(str(tc.topic_id), 1.0) if request.pyq_weights else 1.0
        # Priority = weight * (1 - confidence/2) / estimated_hours
        # confidence: 0=lost, 1=shaky, 2=confident
        confidence_factor = 1 - (tc.confidence / 2)
        priority = (weight * confidence_factor) / tc.estimated_hours

        # Get topic name from database (would need a lookup)
        scored_topics.append({
            "topic_id": tc.topic_id,
            "confidence": tc.confidence,
            "estimated_hours": tc.estimated_hours,
            "weight": weight,
            "priority": priority,
        })

    # Sort by priority descending
    scored_topics.sort(key=lambda x: x["priority"], reverse=True)

    # Greedy allocation
    must_do = []
    if_time = []
    skip = []
    remaining_hours = total_available
    revision_reserve = total_available * 0.15  # 15% for revision
    allocatable_hours = remaining_hours - revision_reserve

    def _why(topic: dict) -> str:
        """Explain a topic's score in the terms the student gave us."""
        conf = topic["confidence"]
        conf_label = {0: "lost", 1: "shaky", 2: "confident"}.get(conf, "?")
        bits = [f"priority score {topic['priority']:.2f}", f"confidence {conf}/2 ({conf_label})"]
        if topic["weight"] > 1.0:
            bits.append(f"PYQ weight {topic['weight']:.1f}x")
        return "; ".join(bits)

    reserve_note = f"{revision_reserve:g}h reserved for revision"
    for topic in scored_topics:
        hours_needed = topic["estimated_hours"]
        why = _why(topic)

        if hours_needed <= allocatable_hours:
            must_do.append({
                "topic_id": str(topic["topic_id"]),
                "hours": hours_needed,
                "reason": f"{why}; fits the {allocatable_hours:g}h left ({reserve_note})",
            })
            allocatable_hours -= hours_needed
        elif hours_needed <= allocatable_hours * 2:
            # Affordable if something higher-scoring slips.
            if_time.append({
                "topic_id": str(topic["topic_id"]),
                "hours": hours_needed,
                "reason": f"{why}; needs {hours_needed:g}h but only {allocatable_hours:g}h free — cover if time permits",
            })
        else:
            skip.append({
                "topic_id": str(topic["topic_id"]),
                "hours": hours_needed,
                "reason": f"{why}; needs {hours_needed:g}h vs {allocatable_hours:g}h free — lowest return on the hours you have",
            })

    # Build buckets
    buckets = [
        PanicModeBucket(
            label="must_do",
            topics=must_do,
            total_hours=sum(t["hours"] for t in must_do),
        ),
        PanicModeBucket(
            label="if_time",
            topics=if_time,
            total_hours=sum(t["hours"] for t in if_time),
        ),
        PanicModeBucket(
            label="skip",
            topics=skip,
            total_hours=sum(t["hours"] for t in skip),
        ),
    ]

    # Generate rationale using AI
    provider = get_provider()
    rationale = await _generate_rationale(request, buckets, total_available)

    return PanicModeResponse(
        buckets=buckets,
        total_available_hours=total_available,
        total_required_hours=sum(t.estimated_hours for t in request.topics),
        rationale=rationale,
    )


async def _generate_rationale(
    request: PanicModeRequest,
    buckets: List[PanicModeBucket],
    total_available: float,
) -> str:
    """Generate plain-language rationale for the triage plan."""
    provider = get_provider()

    must_do_count = len(buckets[0].topics)
    if_time_count = len(buckets[1].topics)
    skip_count = len(buckets[2].topics)

    prompt = f"""Generate a concise, encouraging rationale for this exam triage plan:

EXAM DATE: {request.exam_date}
TOTAL AVAILABLE HOURS: {total_available:.1f}
MUST-DO TOPICS: {must_do_count}
IF-TIME TOPICS: {if_time_count}
SKIP TOPICS: {skip_count}

The rationale should:
1. Explain the scoring logic in simple terms
2. Justify why topics were skipped
3. Be encouraging but honest
4. 2-3 sentences max"""

    try:
        result = await provider.answer_from_context(
            question=prompt,
            context="",
            language="en",
        )
        return result.get("answer", _fallback_rationale(buckets, total_available))
    except Exception:
        return _fallback_rationale(buckets, total_available)


def _fallback_rationale(buckets: List[PanicModeBucket], total_available: float) -> str:
    """Fallback rationale if AI fails."""
    must_do = buckets[0]
    if_time = buckets[1]
    skip = buckets[2]

    parts = []
    parts.append(f"You have {total_available:.1f} hours. Focus on {len(must_do.topics)} must-do topics ({must_do.total_hours:.1f}h).")
    if if_time.topics:
        parts.append(f"If time permits, cover {len(if_time.topics)} additional topics ({if_time.total_hours:.1f}h).")
    if skip.topics:
        parts.append(f"Skip {len(skip.topics)} low-return topics ({skip.total_hours:.1f}h) — not enough time for the effort required.")
    return " ".join(parts)


async def get_topic_details_for_panic(user_id: UUID, subject_id: UUID) -> List[dict]:
    """Get topic details needed for Panic Mode input."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT t.id, t.name, t.estimated_hours, tp.confidence
            FROM topics t
            LEFT JOIN topic_progress tp ON t.id = tp.topic_id AND tp.user_id = $1
            WHERE t.subject_id = $2 AND t.is_confirmed = true
            ORDER BY t.order_index
            """,
            user_id, subject_id
        )
    return [dict(row) for row in rows]