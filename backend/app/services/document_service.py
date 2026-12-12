"""Document processing service."""

import hashlib
import io
import fitz  # PyMuPDF
from typing import List, Tuple
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction, get_supabase
from app.core.logging import get_logger
from app.schemas.documents import (
    DocumentCreate,
    DocumentResponse,
    DocumentChunkBase,
    ExtractionResult,
)
from app.schemas.jobs import ProcessingJobCreate, ProcessingJobUpdate

logger = get_logger(__name__)


async def create_document_record(doc_data: DocumentCreate) -> DocumentResponse:
    """Create a document record in the database."""
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO documents (user_id, filename, file_size, mime_type, document_type, subject_id, storage_path, file_hash, status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'uploaded')
            RETURNING id, user_id, filename, file_size, mime_type, document_type, subject_id, status, error_message, created_at, updated_at
            """,
            doc_data.user_id,
            doc_data.filename,
            doc_data.file_size,
            doc_data.mime_type,
            doc_data.document_type,
            doc_data.subject_id,
            doc_data.storage_path,
            doc_data.file_hash,
        )
        return DocumentResponse(**dict(row))


async def get_document(document_id: UUID, user_id: UUID) -> DocumentResponse | None:
    """Get a document by ID, scoped to user."""
    async with get_db_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM documents WHERE id = $1 AND user_id = $2",
            document_id, user_id
        )
        return DocumentResponse(**dict(row)) if row else None


async def update_document_status(
    document_id: UUID,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update document processing status."""
    async with get_db_transaction() as conn:
        await conn.execute(
            "UPDATE documents SET status = $1, error_message = $2, updated_at = NOW() WHERE id = $3",
            status, error_message, document_id
        )


async def extract_text_from_pdf(file_path: str) -> Tuple[str, List[dict]]:
    """Extract text with page boundaries from PDF using PyMuPDF."""
    doc = fitz.open(file_path)
    full_text = []
    page_metadata = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():
            full_text.append(f"[Page {page_num + 1}]\n{text}")
            page_metadata.append({
                "page": page_num + 1,
                "char_count": len(text),
            })

    doc.close()
    return "\n\n".join(full_text), page_metadata


async def create_chunks(
    document_id: UUID,
    text: str,
    page_metadata: List[dict],
) -> List[DocumentChunkBase]:
    """Create text chunks with page metadata."""
    chunks = []
    chunk_size = 1000
    overlap = 200

    current_pos = 0
    chunk_index = 0

    while current_pos < len(text):
        end_pos = min(current_pos + chunk_size, len(text))
        chunk_text = text[current_pos:end_pos]

        # Find which page this chunk belongs to
        page_num = 1
        for pm in page_metadata:
            if current_pos < pm.get("char_count", 0):
                page_num = pm["page"]
                break

        chunks.append(DocumentChunkBase(
            document_id=document_id,
            page_number=page_num,
            chunk_index=chunk_index,
            text=chunk_text,
            token_count=len(chunk_text) // 4,  # rough estimate
        ))

        chunk_index += 1
        current_pos = end_pos - overlap

    return chunks


async def save_chunks(chunks: List[DocumentChunkBase]) -> List[UUID]:
    """Save chunks to database and return their IDs."""
    chunk_ids = []
    async with get_db_transaction() as conn:
        for chunk in chunks:
            row = await conn.fetchrow(
                """
                INSERT INTO document_chunks (document_id, page_number, chunk_index, text, token_count)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
                """,
                chunk.document_id,
                chunk.page_number,
                chunk.chunk_index,
                chunk.text,
                chunk.token_count,
            )
            chunk_ids.append(row["id"])
    return chunk_ids


async def create_processing_job(job_data: ProcessingJobCreate) -> UUID:
    """Create a processing job record."""
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO processing_jobs (user_id, document_id, job_type, idempotency_key, payload, status)
            VALUES ($1, $2, $3, $4, $5, 'queued')
            ON CONFLICT (idempotency_key) DO UPDATE SET
                status = 'queued',
                retry_count = processing_jobs.retry_count + 1,
                updated_at = NOW()
            RETURNING id
            """,
            job_data.user_id,
            job_data.document_id,
            job_data.job_type,
            job_data.idempotency_key,
            job_data.payload,
        )
        return row["id"]


async def update_processing_job(job_id: UUID, update: ProcessingJobUpdate) -> None:
    """Update processing job status."""
    async with get_db_transaction() as conn:
        await conn.execute(
            """
            UPDATE processing_jobs
            SET status = COALESCE($1, status),
                progress = COALESCE($2, progress),
                error_code = COALESCE($3, error_code),
                error_message = COALESCE($4, error_message),
                retry_count = COALESCE($5, retry_count),
                result = COALESCE($6, result),
                started_at = COALESCE($7, started_at),
                completed_at = COALESCE($8, completed_at),
                updated_at = NOW()
            WHERE id = $9
            """,
            update.status,
            update.progress,
            update.error_code,
            update.error_message,
            update.retry_count,
            update.result,
            None,  # started_at
            None,  # completed_at
            job_id,
        )


def compute_file_hash(file_path: str) -> str:
    """Compute SHA256 hash of file for idempotency."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def compute_bytes_hash(content: bytes) -> str:
    """Compute SHA256 hash of bytes for idempotency."""
    return hashlib.sha256(content).hexdigest()


async def download_from_storage(storage_path: str) -> bytes:
    """Download file from Supabase storage."""
    supabase = get_supabase()
    # storage_path format: user_id/uuid.pdf
    bucket = supabase.storage.from_("documents")
    response = bucket.download(storage_path)
    return response


async def extract_text_from_pdf_bytes(content: bytes) -> Tuple[str, List[dict]]:
    """Extract text with page boundaries from PDF bytes using PyMuPDF."""
    doc = fitz.open(stream=content, filetype="pdf")
    full_text = []
    page_metadata = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():
            full_text.append(f"[Page {page_num + 1}]\n{text}")
            page_metadata.append({
                "page": page_num + 1,
                "char_count": len(text),
            })

    doc.close()
    return "\n\n".join(full_text), page_metadata


async def save_confirmed_extraction(
    document_id: UUID,
    user_id: UUID,
    subject_data: dict,
    units_data: List[dict],
    events_data: List[dict],
) -> dict:
    """Save confirmed extraction data: subject, topics, events."""
    from uuid import uuid4
    
    async with get_db_transaction() as conn:
        # Create subject
        subject_row = await conn.fetchrow(
            """
            INSERT INTO subjects (user_id, name, code, semester, credits)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id
            """,
            user_id,
            subject_data.get("name"),
            subject_data.get("code"),
            subject_data.get("semester"),
            subject_data.get("credits"),
        )
        subject_id = subject_row["id"]

        # Create topics
        topic_id_map = {}  # (unit, topic_name) -> topic_id
        for unit_data in units_data:
            unit_name = unit_data["name"]
            for topic_data in unit_data.get("topics", []):
                topic_row = await conn.fetchrow(
                    """
                    INSERT INTO topics (user_id, subject_id, unit, name, source_pages, estimated_hours, order_index, is_confirmed)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, true)
                    RETURNING id
                    """,
                    user_id,
                    subject_id,
                    unit_name,
                    topic_data["name"],
                    topic_data.get("source_pages", []),
                    topic_data.get("estimated_hours"),
                    topic_data.get("order_index", 0),
                )
                topic_id_map[(unit_name, topic_data["name"])] = topic_row["id"]

        # Create events
        for event_data in events_data:
            await conn.execute(
                """
                INSERT INTO academic_events (user_id, subject_id, title, event_type, date, description, source_document_id)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                user_id,
                subject_id,
                event_data["title"],
                event_data["type"],
                event_data.get("date"),
                event_data.get("description"),
                document_id,
            )

        # Update document status
        await conn.execute(
            "UPDATE documents SET status = 'completed', updated_at = NOW() WHERE id = $1",
            document_id
        )

    return {"subject_id": str(subject_id), "topics_created": len(topic_id_map), "events_created": len(events_data)}