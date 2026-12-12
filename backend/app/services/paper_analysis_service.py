"""PYQ Heatmap and past paper analysis service."""

from typing import List, Optional
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction
from app.core.logging import get_logger
from app.providers.factory import get_provider
from app.schemas.panic_mode import (
    PastPaperUpload,
    PastPaperQuestion,
    QuestionTopicMapping,
    PYQHeatmapEntry,
    PYQHeatmapResponse,
)

logger = get_logger(__name__)


async def upload_past_paper(user_id: UUID, paper: PastPaperUpload) -> UUID:
    """Upload a past paper and create document record."""
    # This would integrate with document_service.create_document_record
    # For now, return a placeholder
    logger.info(f"Uploading past paper for subject {paper.subject_id}, year {paper.year}")
    return UUID(int=0)


async def extract_questions_from_paper(
    user_id: UUID,
    document_id: UUID,
    paper_text: str,
    year: int,
) -> List[PastPaperQuestion]:
    """Extract questions from past paper text."""
    provider = get_provider()

    # This would use AI to extract questions
    # Simplified for now
    return []


async def map_questions_to_topics(
    user_id: UUID,
    subject_id: UUID,
    questions: List[PastPaperQuestion],
) -> List[QuestionTopicMapping]:
    """Map extracted questions to syllabus topics."""
    provider = get_provider()

    # Get confirmed topics
    async with get_db_connection() as conn:
        topic_rows = await conn.fetch(
            "SELECT id, name, unit FROM topics WHERE subject_id = $1 AND is_confirmed = true",
            subject_id
        )
    topics = [dict(row) for row in topic_rows]

    if not topics:
        return []

    # Prepare for AI
    question_dicts = [
        {"id": f"q{i}", "text": q.question_text, "marks": q.marks}
        for i, q in enumerate(questions)
    ]
    topic_dicts = [{"id": str(t["id"]), "name": t["name"], "unit": t["unit"]} for t in topics]

    ai_result = await provider.map_questions_to_topics(question_dicts, topic_dicts)

    mappings = []
    for m in ai_result.get("mappings", []):
        mappings.append(QuestionTopicMapping(
            question_id=m["question_id"],
            topic_id=UUID(m["topic_id"]),
            confidence=m["confidence"],
            reasoning=m["reasoning"],
        ))

    return mappings


async def save_question_mappings(
    user_id: UUID,
    document_id: UUID,
    mappings: List[QuestionTopicMapping],
    questions: List[PastPaperQuestion],
) -> None:
    """Save question-topic mappings to database."""
    async with get_db_transaction() as conn:
        for i, mapping in enumerate(mappings):
            question = questions[int(mapping.question_id[1:])] if mapping.question_id.startswith("q") else questions[0]
            await conn.execute(
                """
                INSERT INTO paper_topics (user_id, document_id, topic_id, question_text, marks, year, confidence, reasoning)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                user_id,
                document_id,
                mapping.topic_id,
                question.question_text,
                question.marks,
                question.year,
                mapping.confidence,
                mapping.reasoning,
            )


async def generate_heatmap(user_id: UUID, subject_id: UUID) -> PYQHeatmapResponse:
    """Generate PYQ heatmap for a subject."""
    async with get_db_connection() as conn:
        # Get all paper topic mappings for this subject
        rows = await conn.fetch(
            """
            SELECT pt.topic_id, t.name as topic_name, t.unit, pt.marks, pt.year, pt.confidence
            FROM paper_topics pt
            JOIN topics t ON pt.topic_id = t.id
            WHERE pt.user_id = $1 AND t.subject_id = $2
            """,
            user_id, subject_id
        )

    if not rows:
        return PYQHeatmapResponse(
            subject_id=subject_id,
            papers_analyzed=0,
            heatmap=[],
        )

    # Aggregate by topic
    topic_stats = {}
    years = set()

    for row in rows:
        topic_id = row["topic_id"]
        years.add(row["year"])

        if topic_id not in topic_stats:
            topic_stats[topic_id] = {
                "topic_name": row["topic_name"],
                "unit": row["unit"],
                "frequency": 0,
                "total_marks": 0,
            }
        topic_stats[topic_id]["frequency"] += 1
        topic_stats[topic_id]["total_marks"] += row["marks"]

    # Calculate weights
    max_marks = max((s["total_marks"] for s in topic_stats.values()), default=1)
    heatmap = []

    for topic_id, stats in topic_stats.items():
        weight = stats["total_marks"] / max_marks if max_marks > 0 else 0
        heatmap.append(PYQHeatmapEntry(
            topic_id=topic_id,
            topic_name=stats["topic_name"],
            unit=stats["unit"],
            frequency=stats["frequency"],
            total_marks=stats["total_marks"],
            weight=round(weight, 3),
        ))

    # Sort by weight descending
    heatmap.sort(key=lambda x: x.weight, reverse=True)

    return PYQHeatmapResponse(
        subject_id=subject_id,
        papers_analyzed=len(years),
        heatmap=heatmap,
    )


async def get_pyq_weights_for_subject(user_id: UUID, subject_id: UUID) -> dict:
    """Get PYQ weights for Panic Mode."""
    heatmap = await generate_heatmap(user_id, subject_id)
    return {str(entry.topic_id): entry.weight for entry in heatmap.heatmap}