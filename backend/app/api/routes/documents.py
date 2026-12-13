"""Document upload and processing routes."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks

from app.core.database import get_supabase
from app.core.security import get_current_user_id
from app.services.document_service import (
    create_document_record,
    get_document,
    create_processing_job,
    compute_bytes_hash,
    save_confirmed_extraction,
)
from app.schemas.documents import (
    DocumentCreate,
    DocumentResponse,
    ExtractionResult,
    DocumentReviewRequest,
)
from app.schemas.common import PaginatedResponse
from app.schemas.common import SuccessResponse

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_TYPES = ["application/pdf", "text/plain"]


async def _drain_queue(limit: int = 8) -> None:
    """Background task: process whatever the upload just queued."""
    from app.worker.processor import run_pending_jobs
    try:
        await run_pending_jobs(limit=limit)
    except Exception as e:  # never crash the response path
        from app.core.logging import get_logger
        get_logger(__name__).error(f"Background queue drain failed: {e}")


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(...),
    subject_id: str = Form(None),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    user_id: str = Depends(get_current_user_id),
):
    """Upload a document for processing."""
    # Validate file
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)}MB",
        )

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_TYPES)}",
        )

    content = await file.read()

    # Compute hash for idempotency
    file_hash = compute_bytes_hash(content)

    # Check for duplicate
    supabase = get_supabase()
    existing = await supabase.table("documents").select("id").eq("user_id", user_id).eq("file_hash", file_hash).execute()
    if existing.data:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document already uploaded",
        )

    # Upload to Supabase Storage
    file_ext = file.filename.split(".")[-1] if "." in file.filename else "pdf"
    safe_filename = f"{uuid.uuid4()}.{file_ext}"
    storage_path = f"{user_id}/{safe_filename}"

    bucket = supabase.storage.from_("documents")
    try:
        await bucket.upload(storage_path, content, {"content-type": file.content_type})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Storage upload failed: {e}",
        )

    # Create document record
    doc_data = DocumentCreate(
        user_id=uuid.UUID(user_id),
        filename=file.filename,
        file_size=len(content),
        mime_type=file.content_type,
        document_type=document_type,
        subject_id=uuid.UUID(subject_id) if subject_id else None,
        storage_path=storage_path,
        file_hash=file_hash,
    )

    document = await create_document_record(doc_data)

    # Queue ingestion; the worker (or POST /jobs/process) drains it.
    await create_processing_job({
        "user_id": uuid.UUID(user_id),
        "document_id": document.id,
        "job_type": "ingestion",
        "idempotency_key": file_hash,
    })

    # Drain the queue in the background so processing starts immediately,
    # without waiting on an external cron.
    background_tasks.add_task(_drain_queue, 8)

    return document


@router.get("", response_model=PaginatedResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 20,
    document_type: str = None,
    status: str = None,
    user_id: str = Depends(get_current_user_id),
):
    """List documents for the current user."""
    supabase = get_supabase()
    query = supabase.table("documents").select("*", count="exact").eq("user_id", user_id)
    
    if document_type:
        query = query.eq("document_type", document_type)
    if status:
        query = query.eq("status", status)
    
    # Apply pagination
    start = (page - 1) * page_size
    end = start + page_size - 1
    query = query.range(start, end).order("created_at", desc=True)

    result = await query.execute()

    total = len(result.data or []) + start
    total_pages = max(1, (total + page_size - 1) // page_size)

    return PaginatedResponse(
        items=result.data or [],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document_by_id(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get document by ID."""
    document = await get_document(uuid.UUID(document_id), uuid.UUID(user_id))
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return document


@router.post("/{document_id}/review", response_model=SuccessResponse)
async def review_extraction(
    document_id: str,
    review: DocumentReviewRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Review and confirm extracted data."""
    document = await get_document(uuid.UUID(document_id), uuid.UUID(user_id))
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    if document.status != "review_required":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document not ready for review",
        )

    # Save confirmed extraction data
    await save_confirmed_extraction(
        document_id=uuid.UUID(document_id),
        user_id=uuid.UUID(user_id),
        subject_data=review.confirmed_subject.model_dump(),
        units_data=[u.model_dump() for u in review.confirmed_units],
        events_data=[e.model_dump() for e in review.confirmed_events],
    )

    return SuccessResponse(message="Extraction confirmed and saved")


@router.get("/{document_id}/extraction")
async def get_extraction_result(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get the AI extraction result for review.

    Syllabi return the subject/units/events shape; past papers return the
    question-to-topic mapping summary instead.
    """
    document = await get_document(uuid.UUID(document_id), uuid.UUID(user_id))
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    supabase = get_supabase()
    job = await supabase.table("processing_jobs").select("result").eq("document_id", document_id).eq("job_type", "extraction").order("created_at", desc=True).limit(1).execute()

    if not job.data or not job.data[0].get("result"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extraction result not found",
        )

    result = job.data[0]["result"]
    if document.document_type == "past_paper":
        return result
    return ExtractionResult(**result)


@router.get("/{document_id}/view")
async def view_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Generate a presigned URL to view/download the document file."""
    document = await get_document(uuid.UUID(document_id), uuid.UUID(user_id))
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    supabase = get_supabase()
    bucket = supabase.storage.from_("documents")
    try:
        url = bucket.create_signed_url(document.storage_path, 3600)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate view URL: {e}",
        )

    return {"url": url.get("signedURL") or url.get("signedUrl") or url}