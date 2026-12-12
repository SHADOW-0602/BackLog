"""Shared job-processing logic.

Used by both the standalone worker (`runner.py`) and the HTTP endpoint
(`/api/v1/jobs/process`), which lets the app process queued jobs without a
dedicated always-on worker process.
"""

from typing import List, Optional

from app.core.database import get_db_connection, get_db_transaction
from app.core.logging import get_logger
from app.services.document_service import (
    extract_text_from_pdf_bytes,
    download_from_storage,
    create_chunks,
    save_chunks,
    update_document_status,
    update_processing_job,
)
from app.core.config import settings
from app.providers.factory import get_provider
from app.schemas.documents import ExtractionResult
from app.schemas.jobs import ProcessingJobUpdate

logger = get_logger(__name__)


async def claim_next_job() -> Optional[dict]:
    """Atomically claim one queued job. Returns None when the queue is empty."""
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, user_id, document_id, job_type, payload, retry_count
            FROM processing_jobs
            WHERE status = 'queued'
            ORDER BY created_at
            LIMIT 1
            FOR UPDATE SKIP LOCKED
            """
        )
        if not row:
            return None
        await conn.execute(
            "UPDATE processing_jobs SET status = 'processing', updated_at = NOW() WHERE id = $1",
            row["id"],
        )
    return dict(row)


async def process_one_job() -> bool:
    """Claim and process a single job. Returns True if a job was handled."""
    job = await claim_next_job()
    if not job:
        return False

    job_id = job["id"]
    logger.info(f"Processing job {job_id} (type: {job['job_type']})")

    await update_processing_job(job_id, ProcessingJobUpdate(status="processing", progress=10))

    try:
        handler = {
            "ingestion": _process_ingestion,
            "extraction": _process_extraction,
            "embedding": _process_embedding,
            "replan": _process_replan,
            "pyq_analysis": _process_pyq,
        }.get(job["job_type"])

        if handler is None:
            raise ValueError(f"Unknown job type: {job['job_type']}")

        await handler(job_id, job["document_id"], job["user_id"], job["payload"] or {})

        await update_processing_job(job_id, ProcessingJobUpdate(
            status="completed",
            progress=100,
            result=None,
        ))
        logger.info(f"Job {job_id} completed")
        return True

    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}", exc_info=True)
        retry_count = (job["retry_count"] or 0) + 1
        max_retries = settings.worker_max_retries
        if retry_count >= max_retries:
            await update_processing_job(job_id, ProcessingJobUpdate(
                status="failed",
                error_code="MAX_RETRIES_EXCEEDED",
                error_message=str(e)[:500],
                retry_count=retry_count,
            ))
        else:
            await update_processing_job(job_id, ProcessingJobUpdate(
                status="queued",
                error_message=str(e)[:500],
                retry_count=retry_count,
            ))
        return True


async def run_pending_jobs(limit: int = 5) -> int:
    """Process up to `limit` queued jobs. Returns the number handled."""
    handled = 0
    for _ in range(limit):
        try:
            if not await process_one_job():
                break
            handled += 1
        except Exception as e:
            logger.error(f"Queue loop error: {e}")
            break
    return handled


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

async def _process_ingestion(job_id: str, document_id: str, user_id: str, payload: dict):
    """Extract text from the stored PDF and create chunks."""
    async with get_db_connection() as conn:
        doc = await conn.fetchrow(
            "SELECT storage_path, document_type FROM documents WHERE id = $1",
            document_id,
        )

    if not doc:
        raise ValueError("Document not found")

    await update_processing_job(job_id, ProcessingJobUpdate(progress=20))

    file_bytes = await download_from_storage(doc["storage_path"])
    text, page_metadata = await extract_text_from_pdf_bytes(file_bytes)
    if not text.strip():
        raise ValueError("No text extracted from document")

    await update_processing_job(job_id, ProcessingJobUpdate(progress=40))

    chunks = await create_chunks(document_id, text, page_metadata)
    await save_chunks(chunks)

    if doc["document_type"] in ("syllabus", "past_paper", "notice"):
        await update_document_status(document_id, "review_required")
    else:
        await update_document_status(document_id, "completed")

    # Chain an extraction job so document_type users get AI parsing next.
    if doc["document_type"] in ("syllabus", "past_paper", "notice"):
        async with get_db_transaction() as conn:
            await conn.execute(
                """
                INSERT INTO processing_jobs (user_id, document_id, job_type, idempotency_key, payload, status)
                SELECT user_id, id, 'extraction', id || '-extraction', '{}', 'queued'
                FROM documents WHERE id = $1
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                document_id,
            )


async def _process_extraction(job_id: str, document_id: str, user_id: str, payload: dict):
    """Run AI extraction for a document."""
    provider = get_provider()

    async with get_db_connection() as conn:
        doc = await conn.fetchrow("SELECT * FROM documents WHERE id = $1", document_id)
        chunks = await conn.fetch(
            "SELECT text, page_number FROM document_chunks WHERE document_id = $1 ORDER BY chunk_index",
            document_id,
        )

    if not doc or not chunks:
        raise ValueError("Document or chunks not found")

    full_text = "\n\n".join(f"[Page {c['page_number']}]\n{c['text']}" for c in chunks)
    page_metadata = [{"page": c["page_number"], "char_count": len(c["text"])} for c in chunks]

    await update_processing_job(job_id, ProcessingJobUpdate(progress=30))

    result: dict
    if doc["document_type"] == "syllabus":
        extraction = ExtractionResult(**(await provider.extract_academic_data(full_text, page_metadata)))
        result = {
            "subject": extraction.subject.model_dump(),
            "units": [u.model_dump() for u in extraction.units],
            "events": [e.model_dump() for e in extraction.events],
            "uncertainties": extraction.uncertainties,
        }
    elif doc["document_type"] == "notice":
        events = await _fetch_known_events(doc["user_id"])
        result = await provider.parse_notice(full_text, events)
    else:  # past_paper — full question extraction + topic mapping
        from app.services.paper_analysis_service import analyse_paper
        if doc.get("subject_id"):
            result = await analyse_paper(doc["user_id"], document_id, doc["subject_id"])
            await update_processing_job(job_id, ProcessingJobUpdate(progress=90))
        else:
            result = {"questions": 0, "mapped": 0, "error": "paper has no subject"}

        await update_processing_job(job_id, ProcessingJobUpdate(result=result))
        await update_document_status(document_id, "completed")
        return

    await update_processing_job(job_id, ProcessingJobUpdate(progress=80, result=result))
    await update_document_status(document_id, "review_required")


async def _fetch_known_events(user_id) -> List[dict]:
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT id, subject_id, title, event_type, date FROM academic_events WHERE user_id = $1",
            user_id,
        )
    return [dict(r) for r in rows]


async def _process_embedding(job_id: str, document_id: str, user_id: str, payload: dict):
    """Queue a row per chunk so the vector index stays consistent (embeddings optional)."""
    async with get_db_connection() as conn:
        await conn.execute(
            "UPDATE document_chunks SET embedding = NULL WHERE document_id = $1",
            document_id,
        )
    await update_processing_job(job_id, ProcessingJobUpdate(progress=100))


async def _process_replan(job_id: str, document_id: str, user_id: str, payload: dict):
    from app.services.planner_service import replan_remaining
    await replan_remaining(user_id, payload.get("reason", "Manual replan"))
    await update_processing_job(job_id, ProcessingJobUpdate(progress=100))


async def _process_pyq(job_id: str, document_id: str, user_id: str, payload: dict):
    """Extract questions from a past paper and map them to confirmed topics."""
    from app.services.paper_analysis_service import analyse_paper
    async with get_db_connection() as conn:
        doc = await conn.fetchrow(
            "SELECT subject_id FROM documents WHERE id = $1", document_id
        )
    if doc and doc["subject_id"]:
        await analyse_paper(user_id, document_id, doc["subject_id"])
    await update_processing_job(job_id, ProcessingJobUpdate(progress=100))