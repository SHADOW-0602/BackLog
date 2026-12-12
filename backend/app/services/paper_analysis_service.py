"""PYQ Heatmap: extract questions from past papers, map them to syllabus topics."""

import re
from typing import List

from app.core.database import get_db_connection, get_db_transaction
from app.core.logging import get_logger
from app.providers.factory import get_provider
from app.providers.jsonutil import dumps as jdumps, loads as jloads

logger = get_logger(__name__)

# Matches "Q1.", "1.", "a)", "(a)" ... at the start of a question line.
_QNUM = re.compile(r"^\s*(?:\(?[A-Za-z]\)|\(?\d{1,2}[\.\)]|[Qq]\d{1,2}[\.\)])\s+")
# "[10 marks]" / "(5 marks)" / "10M" style weightage, anywhere in the line.
_MARKS = re.compile(r"[\[\(]\s*(\d{1,3})\s*(?:marks?|m)\s*[\]\)]", re.IGNORECASE)
# Page markers this service injects while building chunk text.
_PAGE_MARK = re.compile(r"\[Page\s+\d+\]")


def _split_questions(text: str) -> List[dict]:
    """Split paper text into questions, capturing marks when printed."""
    # Page markers are our own artifact — drop them so a question's marks stay
    # at the end of the (joined) question text.
    cleaned = _PAGE_MARK.sub(" ", text)

    questions: List[dict] = []
    buffer: List[str] = []

    def flush():
        if not buffer:
            return
        body = " ".join(s.strip() for s in buffer if s.strip())
        buffer.clear()
        if not body:
            return
        m = _MARKS.search(body)
        marks = int(m.group(1)) if m else 0
        text_only = _MARKS.sub("", body).strip()
        text_only = _QNUM.sub("", text_only).strip()
        if text_only:
            questions.append({"text": text_only, "marks": marks})

    for line in cleaned.splitlines():
        if _QNUM.match(line):
            flush()
            buffer.append(line)
        elif buffer:
            buffer.append(line)
        # lines before the first question are headers — ignored
    flush()
    return questions


async def analyse_paper(user_id, document_id, subject_id) -> dict:
    """Extract questions from a stored past paper and map them to topics."""
    provider = get_provider()

    async with get_db_connection() as conn:
        doc = await conn.fetchrow(
            "SELECT id, filename FROM documents WHERE id = $1", document_id
        )
        chunks = await conn.fetch(
            "SELECT text, page_number FROM document_chunks WHERE document_id = $1 ORDER BY chunk_index",
            document_id,
        )
        topics = await conn.fetch(
            "SELECT id, name, unit FROM topics WHERE subject_id = $1 AND is_confirmed = true",
            subject_id,
        )

    if not doc or not chunks:
        raise ValueError("Paper has no extracted text")
    if not topics:
        raise ValueError("No confirmed topics for this subject")

    full_text = "\n".join(c["text"] for c in chunks)
    questions = _split_questions(full_text)
    logger.info(f"paper {document_id}: {len(questions)} question(s) detected")

    mappings = []
    if questions:
        year = _year_from_filename(doc["filename"])
        topic_dicts = [
            {"id": str(t["id"]), "name": t["name"], "unit": t["unit"]} for t in topics
        ]
        ai = await provider.map_questions_to_topics(
            questions=[{"id": f"q{i}", "text": q["text"], "marks": q["marks"]}
                       for i, q in enumerate(questions)],
            topics=topic_dicts,
        )
        valid = {str(t["id"]) for t in topics}
        for m in ai.get("mappings", []):
            tid = str(m.get("topic_id", ""))
            if tid in valid:
                idx = int(str(m.get("question_id", "q0"))[1:] or 0)
                mappings.append({
                    "topic_id": tid,
                    "question": questions[idx]["text"] if idx < len(questions) else "",
                    "marks": questions[idx]["marks"] if idx < len(questions) else 0,
                    "year": year,
                    "confidence": float(m.get("confidence", 0.5)),
                    "reasoning": str(m.get("reasoning", ""))[:300],
                })
            else:
                logger.info(f"  unmapped candidate {m.get('question_id')} -> {tid}")

    async with get_db_transaction() as conn:
        # A re-run should not double-count the same paper.
        await conn.execute(
            "DELETE FROM paper_topics WHERE user_id = $1 AND document_id = $2",
            user_id, document_id,
        )
        for m in mappings:
            await conn.execute(
                """
                INSERT INTO paper_topics
                    (user_id, document_id, topic_id, question_text, marks, year, confidence, reasoning)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                user_id, document_id, m["topic_id"], m["question"],
                m["marks"], m["year"], m["confidence"], m["reasoning"],
            )

    await update_paper_status(document_id, "completed")
    return {"questions": len(questions), "mapped": len(mappings)}


async def update_paper_status(document_id, status: str) -> None:
    from app.services.document_service import update_document_status
    await update_document_status(document_id, status)


def _year_from_filename(filename: str) -> int:
    m = re.search(r"(20\d{2}|19\d{2})", filename or "")
    return int(m.group(1)) if m else 0


async def generate_heatmap(user_id, subject_id) -> dict:
    """Aggregate frequency and marks per topic, from the papers uploaded."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT pt.topic_id, t.name AS topic_name, t.unit,
                   count(*)::int AS frequency, sum(pt.marks)::float AS total_marks,
                   count(DISTINCT pt.year)::int AS years
            FROM paper_topics pt
            JOIN topics t ON pt.topic_id = t.id
            WHERE pt.user_id = $1 AND t.subject_id = $2
            GROUP BY pt.topic_id, t.name, t.unit
            """, user_id, subject_id,
        )
        years = await conn.fetchval(
            """
            SELECT count(DISTINCT pt.year)::int
            FROM paper_topics pt JOIN topics t ON pt.topic_id = t.id
            WHERE pt.user_id = $1 AND t.subject_id = $2 AND pt.year > 0
            """, user_id, subject_id,
        )

    if not rows:
        return {"subject_id": str(subject_id), "papers_analyzed": 0, "heatmap": []}

    top_marks = max((r["total_marks"] for r in rows), default=0) or 1.0
    heatmap = [
        {
            "topic_id": str(r["topic_id"]),
            "topic_name": r["topic_name"],
            "unit": r["unit"],
            "frequency": r["frequency"],
            "total_marks": int(r["total_marks"]),
            "years": r["years"],
            "weight": round(1.0 + (r["total_marks"] / top_marks), 3),
        }
        for r in sorted(rows, key=lambda x: x["total_marks"], reverse=True)
    ]
    return {"subject_id": str(subject_id), "papers_analyzed": years or 0, "heatmap": heatmap}


async def get_pyq_weights_for_subject(user_id, subject_id) -> dict:
    """topic_id -> weight, for feeding Panic Mode and the planner."""
    hm = await generate_heatmap(user_id, subject_id)
    return {e["topic_id"]: e["weight"] for e in hm["heatmap"]}