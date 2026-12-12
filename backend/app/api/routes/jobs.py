"""Job queue routes — lets the API drain queued jobs on demand.

Render's free tier has no always-on background worker, so an external cron
(e.g. cron-job.org, every 1-2 minutes) calls `POST /jobs/process`. This keeps
the service warm and the queue moving.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
from app.worker.processor import process_one_job

router = APIRouter()


@router.post("/process")
async def process_jobs(limit: int = 5):
    """Trigger processing of queued jobs. Safe to call repeatedly (idempotent)."""
    handled = 0
    for _ in range(max(1, min(limit, 20))):
        try:
            if not await process_one_job():
                break
            handled += 1
        except Exception:
            break
    return {"processed": handled, "message": f"Processed {handled} job(s)"}


@router.post("/documents/{document_id}/process")
async def process_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Re-queue a document's ingestion and process it immediately."""
    async with get_db_connection() as conn:
        doc = await conn.fetchrow(
            "SELECT id FROM documents WHERE id = $1 AND user_id = $2",
            UUID(document_id), UUID(user_id)
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        await conn.execute(
            """
            INSERT INTO processing_jobs (user_id, document_id, job_type, idempotency_key, payload, status)
            VALUES ($1, $2, 'ingestion', $3 || '-ingestion', '{}', 'queued')
            ON CONFLICT (idempotency_key) DO UPDATE SET status = 'queued', updated_at = NOW()
            """,
            UUID(user_id), UUID(document_id), document_id,
        )

    handled = 0
    for _ in range(5):
        try:
            if not await process_one_job():
                break
            handled += 1
        except Exception:
            break

    return {"processed": handled, "document_id": document_id}


@router.get("")
async def list_jobs(
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
    user_id: str = Depends(get_current_user_id),
):
    """List the current user's processing jobs."""
    async with get_db_connection() as conn:
        conditions = ["user_id = $1"]
        params = [UUID(user_id)]
        if status:
            conditions.append("status = $2")
            params.append(status)

        where = " AND ".join(conditions)
        total = await conn.fetchval(
            f"SELECT count(*) FROM processing_jobs WHERE {where}", *params
        )
        rows = await conn.fetch(
            f"""
            SELECT id, document_id, job_type, status, progress, error_code, error_message,
                   retry_count, result, created_at, updated_at, completed_at
            FROM processing_jobs WHERE {where}
            ORDER BY created_at DESC LIMIT {page_size} OFFSET {(page - 1) * page_size}
            """,
            *params
        )

    return {
        "items": [dict(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/status")
async def job_status(user_id: str = Depends(get_current_user_id)):
    """Queue depth for the current user."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT status, count(*)::int AS n
            FROM processing_jobs WHERE user_id = $1
            GROUP BY status
            """,
            UUID(user_id)
        )
    counts = {r["status"]: r["n"] for r in rows}
    return {
        "queued": counts.get("queued", 0),
        "processing": counts.get("processing", 0),
        "completed": counts.get("completed", 0),
        "failed": counts.get("failed", 0),
    }