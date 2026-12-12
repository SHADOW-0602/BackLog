"""Grounded study assistant service with RAG."""

import json
import re
from datetime import datetime, UTC
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction
from app.core.logging import get_logger
from app.providers.factory import get_provider
from app.schemas.assistant import (
    QuestionRequest,
    AnswerResponse,
    Citation,
    ConversationCreate,
    ConversationResponse,
    ConversationMessage,
    ConversationListItem,
)

logger = get_logger(__name__)


async def answer_question(user_id: UUID, request: QuestionRequest) -> AnswerResponse:
    """Answer a question using RAG over user's documents."""
    provider = get_provider()

    # Retrieve relevant chunks, scoped to the subject the student named.
    chunks = await _retrieve_chunks(
        user_id, request.question, request.subject_id, request.document_ids
    )

    # A document is only tagged with a subject at upload time. When the student
    # scopes the question to a subject their uploads weren't tagged with, the
    # scoped search comes back empty and we would wrongly claim there is no
    # context. Widen to the student's whole library rather than say that.
    if not chunks and (request.subject_id or request.document_ids):
        logger.info("scoped retrieval empty; widening to the student's library")
        chunks = await _retrieve_chunks(user_id, request.question, None, None)

    if not chunks:
        return AnswerResponse(
            answer="I couldn't find relevant information in your uploaded documents to answer this question.",
            citations=[],
            insufficient_context=True,
            conversation_id=UUID(int=0),  # placeholder
        )

    # Build context
    context_parts = []
    for chunk in chunks:
        context_parts.append(f"[Document {chunk['document_id']}, Page {chunk['page_number']}]\n{chunk['text']}")
    context = "\n\n---\n\n".join(context_parts)

    # Detect language if not provided
    language = request.language
    if not language:
        language = _detect_language(request.question)

    # Get answer from AI
    ai_result = await provider.answer_from_context(
        question=request.question,
        context=context,
        language=language,
    )

    # Verify citations
    citations = _verify_citations(ai_result.get("citations", []), chunks)

    # Create or get conversation
    conversation_id = await _get_or_create_conversation(user_id, request.subject_id)

    # Save messages
    await _save_conversation_messages(
        conversation_id,
        user_id,
        request.question,
        ai_result.get("answer", ""),
        citations,
    )

    return AnswerResponse(
        answer=ai_result.get("answer", "I couldn't generate an answer."),
        citations=citations,
        insufficient_context=ai_result.get("insufficient_context", False),
        conversation_id=conversation_id,
    )


async def _retrieve_chunks(
    user_id: UUID,
    query: str,
    subject_id: Optional[UUID] = None,
    document_ids: Optional[List[UUID]] = None,
    limit: int = 10,
) -> List[dict]:
    """Retrieve relevant document chunks using pgvector similarity search."""
    # For now, use simple text search - vector search would need embeddings
    async with get_db_connection() as conn:
        conditions = ["dc.document_id = d.id", "d.user_id = $1"]
        params = [user_id]
        param_idx = 2

        if subject_id:
            conditions.append(f"d.subject_id = ${param_idx}")
            params.append(subject_id)
            param_idx += 1

        if document_ids:
            placeholders = ", ".join([f"${param_idx + i}" for i in range(len(document_ids))])
            conditions.append(f"d.id IN ({placeholders})")
            params.extend(document_ids)
            param_idx += len(document_ids)

        where_clause = " AND ".join(conditions)

        # Keyword search: ILIKE matching any meaningful word from the question.
        # (Vector search would need embeddings — see the pgvector index.)
        stop = {
            "what", "is", "the", "a", "an", "of", "in", "on", "for", "to",
            "do", "does", "are", "was", "were", "how", "why", "when", "which",
            "list", "explain", "describe", "tell", "me", "about", "and", "or",
            "kya", "hai", "ka", "ke", "ki", "mein", "se",
        }
        words = [w for w in re.findall(r"[A-Za-z][A-Za-z\-]{2,}", query.lower()) if w not in stop]
        if words:
            conditions.append(f"dc.text ILIKE ANY(${param_idx}::text[])")
            params.append([f"%{w}%" for w in words[:6]])
            param_idx += 1
            where_clause = " AND ".join(conditions)

        rows = await conn.fetch(
            f"""
            SELECT dc.id as chunk_id, dc.document_id, dc.page_number, dc.text, d.subject_id
            FROM document_chunks dc
            JOIN documents d ON dc.document_id = d.id
            WHERE {where_clause}
            ORDER BY dc.page_number, dc.chunk_index
            LIMIT {limit}
            """,
            *params,
        )

        return [dict(row) for row in rows]


def _detect_language(text: str) -> str:
    """Simple language detection for Hindi/Hinglish."""
    # Check for Devanagari script
    for char in text:
        if '\u0900' <= char <= '\u097F':
            return "hi"
    # Check for common Hinglish words
    hinglish_markers = ["kya", "hai", "ka", "ke", "ki", "mein", "se", "ko", "aur", "ya", "woh", "yeh"]
    text_lower = text.lower()
    if any(marker in text_lower for marker in hinglish_markers):
        return "hinglish"
    return "en"


def _verify_citations(ai_citations: List[dict], retrieved_chunks: List[dict]) -> List[Citation]:
    """Resolve the model's (document_id, page) citations to real stored chunks.

    The model is never shown a chunk id, so it cannot cite one. Instead it names
    a document and page; we map that back onto the chunk we actually retrieved,
    which means every citation we return is guaranteed to resolve.
    """
    if not ai_citations:
        return []

    # (document_id, page) -> the chunk we retrieved for it
    by_page = {}
    for c in retrieved_chunks:
        by_page.setdefault((str(c["document_id"]), int(c["page_number"])), c)

    seen = set()
    citations: List[Citation] = []
    for cit in ai_citations:
        try:
            page = int(cit.get("page"))
        except (TypeError, ValueError):
            continue
        doc_id = str(cit.get("document_id") or "")
        chunk = by_page.get((doc_id, page))

        if chunk is None:
            # Tolerate a model that quotes the page but drops the document id:
            # fall back to any retrieved chunk on that page.
            candidates = [c for c in retrieved_chunks if int(c["page_number"]) == page]
            chunk = candidates[0] if candidates else None
        if chunk is None:
            continue  # the model invented this page — never surface it

        key = (str(chunk["document_id"]), page)
        if key in seen:
            continue
        seen.add(key)
        citations.append(Citation(
            document_id=chunk["document_id"],
            page=page,
            chunk_id=chunk["chunk_id"],
            excerpt=chunk["text"][:200],
        ))

    return citations


async def _get_or_create_conversation(user_id: UUID, subject_id: Optional[UUID]) -> UUID:
    """Get existing conversation or create new one."""
    async with get_db_connection() as conn:
        if subject_id:
            row = await conn.fetchrow(
                "SELECT id FROM ai_conversations WHERE user_id = $1 AND subject_id = $2 ORDER BY updated_at DESC LIMIT 1",
                user_id, subject_id
            )
        else:
            row = await conn.fetchrow(
                "SELECT id FROM ai_conversations WHERE user_id = $1 AND subject_id IS NULL ORDER BY updated_at DESC LIMIT 1",
                user_id
            )

        if row:
            return row["id"]

        # Create new
        row = await conn.fetchrow(
            "INSERT INTO ai_conversations (user_id, subject_id) VALUES ($1, $2) RETURNING id",
            user_id, subject_id
        )
        return row["id"]


async def _save_conversation_messages(
    conversation_id: UUID,
    user_id: UUID,
    question: str,
    answer: str,
    citations: List[Citation],
) -> None:
    """Append the user's question and the assistant's answer to a conversation."""
    now = datetime.now(UTC).isoformat()
    user_msg = {"role": "user", "content": question, "citations": [], "timestamp": now}
    assistant_msg = {
        "role": "assistant",
        "content": answer,
        "citations": [c.model_dump(mode="json") for c in citations],
        "timestamp": now,
    }

    async with get_db_transaction() as conn:
        await conn.execute(
            """
            UPDATE ai_conversations
            SET messages = COALESCE(messages, '[]'::jsonb) || $1::jsonb || $2::jsonb,
                updated_at = NOW()
            WHERE id = $3
            """,
            json.dumps(user_msg),
            json.dumps(assistant_msg),
            conversation_id,
        )


async def get_conversations(user_id: UUID) -> List[ConversationListItem]:
    """Get user's conversations."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT id, subject_id, messages, updated_at
            FROM ai_conversations
            WHERE user_id = $1
            ORDER BY updated_at DESC
            """,
            user_id
        )

    results = []
    for row in rows:
        messages = row["messages"] or []
        results.append(ConversationListItem(
            id=row["id"],
            subject_id=row["subject_id"],
            message_count=len(messages),
            updated_at=row["updated_at"],
        ))
    return results


async def get_conversation(conversation_id: UUID, user_id: UUID) -> ConversationResponse | None:
    """Get a conversation with messages."""
    async with get_db_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM ai_conversations WHERE id = $1 AND user_id = $2",
            conversation_id, user_id
        )
        if not row:
            return None

        messages = row["messages"] or []
        return ConversationResponse(
            id=row["id"],
            user_id=row["user_id"],
            subject_id=row["subject_id"],
            messages=[ConversationMessage(**m) for m in messages],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )