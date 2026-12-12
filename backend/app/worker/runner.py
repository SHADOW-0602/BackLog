"""Background job worker for document processing."""

import asyncio
import logging
import signal
import sys
from typing import Optional

from app.core.config import settings
from app.core.database import init_db_pool, close_db_pool, get_db_connection, get_db_transaction
from app.core.logging import setup_logging, get_logger
from app.services.document_service import (
    extract_text_from_pdf_bytes,
    download_from_storage,
    create_chunks,
    save_chunks,
    update_document_status,
    update_processing_job,
)
from app.providers.factory import get_provider
from app.schemas.documents import ExtractionResult
from app.schemas.jobs import ProcessingJobUpdate

setup_logging()
logger = get_logger(__name__)

class JobWorker:
    def __init__(self):
        self.running = False
        self.poll_interval = settings.worker_poll_interval
        self.max_retries = settings.worker_max_retries

    async def start(self):
        """Start the worker."""
        await init_db_pool()
        self.running = True
        logger.info("Worker started")

        # Handle graceful shutdown
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._shutdown)

        while self.running:
            try:
                await self._process_next_job()
            except Exception as e:
                logger.error(f"Worker error: {e}", exc_info=True)
            await asyncio.sleep(self.poll_interval)

        await close_db_pool()
        logger.info("Worker stopped")

    def _shutdown(self):
        logger.info("Shutdown signal received")
        self.running = False

    async def _process_next_job(self):
        """Fetch and process the next queued job."""
        async with get_db_connection() as conn:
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
            return

        job_id = row["id"]
        logger.info(f"Processing job {job_id} (type: {row['job_type']})")

        # Mark as processing
        await update_processing_job(job_id, ProcessingJobUpdate(
            status="processing",
            progress=10,
        ))

        try:
            if row["job_type"] == "ingestion":
                await self._process_ingestion(job_id, row["document_id"])
            elif row["job_type"] == "extraction":
                await self._process_extraction(job_id, row["document_id"], row["payload"])
            elif row["job_type"] == "embedding":
                await self._process_embedding(job_id, row["document_id"])
            elif row["job_type"] == "replan":
                await self._process_replan(job_id, row["user_id"], row["payload"])
            elif row["job_type"] == "pyq_analysis":
                await self._process_pyq(job_id, row["document_id"], row["payload"])
            else:
                raise ValueError(f"Unknown job type: {row['job_type']}")

            await update_processing_job(job_id, ProcessingJobUpdate(
                status="completed",
                progress=100,
                completed_at="now()",
            ))
            logger.info(f"Job {job_id} completed successfully")

        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}", exc_info=True)
            retry_count = row["retry_count"] + 1
            if retry_count >= self.max_retries:
                await update_processing_job(job_id, ProcessingJobUpdate(
                    status="failed",
                    error_code="MAX_RETRIES_EXCEEDED",
                    error_message=str(e),
                    retry_count=retry_count,
                ))
            else:
                await update_processing_job(job_id, ProcessingJobUpdate(
                    status="queued",
                    error_message=str(e),
                    retry_count=retry_count,
                ))

    async def _process_ingestion(self, job_id: str, document_id: str):
        """Process document ingestion: extract text, create chunks."""
        # Get document info
        async with get_db_connection() as conn:
            doc = await conn.fetchrow(
                "SELECT storage_path, document_type FROM documents WHERE id = $1",
                document_id
            )

        if not doc:
            raise ValueError("Document not found")

        # Update progress
        await update_processing_job(job_id, ProcessingJobUpdate(progress=20))

        # Download from Supabase storage
        file_bytes = await download_from_storage(doc["storage_path"])

        # Extract text from PDF bytes
        text, page_metadata = await extract_text_from_pdf_bytes(file_bytes)
        if not text.strip():
            raise ValueError("No text extracted from document")

        await update_processing_job(job_id, ProcessingJobUpdate(progress=40))

        # Create chunks
        chunks = await create_chunks(document_id, text, page_metadata)
        await save_chunks(chunks)

        await update_processing_job(job_id, ProcessingJobUpdate(progress=60))

        # Update document status
        if doc["document_type"] in ("syllabus", "past_paper", "notice"):
            await update_document_status(document_id, "review_required")
        else:
            await update_document_status(document_id, "completed")

        await update_processing_job(job_id, ProcessingJobUpdate(progress=80))

        # Create extraction job for syllabus/past_paper/notice
        if doc["document_type"] in ("syllabus", "past_paper", "notice"):
            async with get_db_transaction() as conn:
                await conn.execute(
                    """
                    INSERT INTO processing_jobs (user_id, document_id, job_type, idempotency_key, payload, status)
                    SELECT user_id, id, 'extraction', id || '-extraction', '{}', 'queued'
                    FROM documents WHERE id = $1
                    ON CONFLICT (idempotency_key) DO NOTHING
                    """,
                    document_id
                )

    async def _process_extraction(self, job_id: str, document_id: str, payload: dict):
        """Process AI extraction for syllabus/past_paper/notice."""
        provider = get_provider()

        async with get_db_connection() as conn:
            doc = await conn.fetchrow(
                "SELECT * FROM documents WHERE id = $1", document_id
            )
            chunks = await conn.fetch(
                "SELECT text, page_number FROM document_chunks WHERE document_id = $1 ORDER BY chunk_index",
                document_id
            )

        if not doc or not chunks:
            raise ValueError("Document or chunks not found")

        # Combine text with page metadata
        full_text = "\n\n".join([f"[Page {c['page_number']}]\n{c['text']}" for c in chunks])
        page_metadata = [{"page": c["page_number"], "char_count": len(c["text"])} for c in chunks]

        await update_processing_job(job_id, ProcessingJobUpdate(progress=30))

        # Call AI provider based on document type
        if doc["document_type"] == "syllabus":
            result = await provider.extract_academic_data(full_text, page_metadata)
            extraction = ExtractionResult(**result)

            # Store extraction for review (in a temporary table or job result)
            await update_processing_job(job_id, ProcessingJobUpdate(
                progress=80,
                result={
                    "subject": extraction.subject.model_dump(),
                    "units": [u.model_dump() for u in extraction.units],
                    "events": [e.model_dump() for e in extraction.events],
                    "uncertainties": extraction.uncertainties,
                }
            ))

        elif doc["document_type"] == "notice":
            # Get known events for matching
            events = await conn.fetch(
                "SELECT id, subject_id, title, event_type, date FROM academic_events WHERE user_id = $1",
                doc["user_id"]
            )
            known_events = [dict(e) for e in events]

            result = await provider.parse_notice(full_text, known_events)
            await update_processing_job(job_id, ProcessingJobUpdate(
                progress=80,
                result=result
            ))

        elif doc["document_type"] == "past_paper":
            # Extract questions - simplified for now
            await update_processing_job(job_id, ProcessingJobUpdate(
                progress=80,
                result={"questions": []}
            ))

        await update_document_status(document_id, "review_required")

    async def _process_embedding(self, job_id: str, document_id: str):
        """Generate embeddings for document chunks."""
        # This would use an embedding model
        # For now, mark as completed
        await update_processing_job(job_id, ProcessingJobUpdate(progress=100))
        logger.info(f"Embedding job {job_id} - placeholder implementation")

    async def _process_replan(self, job_id: str, user_id: str, payload: dict):
        """Process plan regeneration."""
        from app.services.planner_service import replan_remaining
        reason = payload.get("reason", "Manual replan")
        await replan_remaining(user_id, reason)
        await update_processing_job(job_id, ProcessingJobUpdate(progress=100))

    async def _process_pyq(self, job_id: str, document_id: str, payload: dict):
        """Process PYQ analysis."""
        from app.services.paper_analysis_service import generate_heatmap
        async with get_db_connection() as conn:
            doc = await conn.fetchrow("SELECT subject_id, user_id FROM documents WHERE id = $1", document_id)
        if doc:
            await generate_heatmap(doc["user_id"], doc["subject_id"])
        await update_processing_job(job_id, ProcessingJobUpdate(progress=100))


async def main():
    worker = JobWorker()
    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())