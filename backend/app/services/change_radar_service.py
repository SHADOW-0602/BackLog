"""Change Radar service for notice parsing and diff generation."""

import hashlib
import json
import re
from datetime import date
from typing import List
from uuid import UUID

from app.core.database import get_db_connection, get_db_transaction
from app.core.logging import get_logger
from app.providers.factory import get_provider
from app.schemas.change_radar import (
    ParsedChange,
    NoticeParseResult,
    MatchedChange,
    ChangeProposal,
    ChangeApprovalRequest,
    ChangeLogEntry,
    ChangeRadarDiff,
)
from app.schemas.planner import AcademicEventResponse
from app.services.planner_service import replan_remaining

logger = get_logger(__name__)


async def parse_notice(user_id: UUID, notice_text: str) -> ChangeProposal:
    """Parse a notice and create a change proposal."""
    provider = get_provider()

    # Get known events for matching
    known_events = await _get_known_events(user_id)

    # Hash for idempotency
    notice_hash = hashlib.sha256(notice_text.encode()).hexdigest()

    # Check for duplicate
    async with get_db_connection() as conn:
        existing = await conn.fetchrow(
            "SELECT * FROM change_proposals WHERE user_id = $1 AND notice_hash = $2",
            user_id, notice_hash
        )
        if existing:
            return ChangeProposal(**dict(existing))

    # Parse with AI
    ai_result = await provider.parse_notice(notice_text, known_events)
    notice_result = NoticeParseResult(**ai_result)

    # Match changes to existing events
    matched_changes = await _match_changes(user_id, notice_result.changes, known_events)

    # Create proposal
    async with get_db_transaction() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO change_proposals (user_id, notice_text, notice_hash, proposed_changes, status)
            VALUES ($1, $2, $3, $4::jsonb, 'pending')
            RETURNING *
            """,
            user_id,
            notice_text,
            notice_hash,
            json.dumps([c.model_dump(mode="json") for c in matched_changes]),
        )
        return ChangeProposal(**dict(row))


async def _get_known_events(user_id: UUID) -> List[dict]:
    """Get known events for matching."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT id, subject_id, title, event_type, date
            FROM academic_events
            WHERE user_id = $1
            """,
            user_id
        )
    return [dict(row) for row in rows]


async def _match_changes(
    user_id: UUID,
    parsed_changes: List[ParsedChange],
    known_events: List[dict],
) -> "List[MatchedChange]":
    """Match parsed changes to known events using deterministic logic."""
    subjects = {str(s["id"]): s for s in await _load_subjects_for(known_events)}

    matched = []
    for change in parsed_changes:
        best_match = None
        best_score = 0.0

        for event in known_events:
            subject = subjects.get(str(event.get("subject_id")))
            score = _calculate_match_score(change, event, subject)
            if score > best_score:
                best_score = score
                best_match = event

        status = "matched" if best_score >= 0.5 else "needs_confirmation"
        if best_score < 0.2:
            status = "no_match"

        matched.append(MatchedChange(
            parsed_change=change,
            matched_event_id=best_match["id"] if best_match else None,
            match_confidence=round(best_score, 3),
            status=status,
        ))

    return matched


async def _load_subjects_for(known_events: List[dict]) -> List[dict]:
    """Fetch the subjects referenced by ``known_events``."""
    subject_ids = {str(e.get("subject_id")) for e in known_events if e.get("subject_id")}
    # keep only real UUIDs
    valid = [i for i in subject_ids if _is_uuid(i)]
    if not valid:
        return []
    async with get_db_connection() as conn:
        placeholders = ", ".join(f"${n + 1}" for n in range(len(valid)))
        rows = await conn.fetch(
            f"SELECT id, name, code FROM subjects WHERE id IN ({placeholders})",
            *valid
        )
    return [dict(r) for r in rows]


def _is_uuid(value: str) -> bool:
    try:
        UUID(str(value))
        return True
    except (ValueError, AttributeError, TypeError):
        return False



def _is_uuid(value: str) -> bool:
    try:
        UUID(str(value))
        return True
    except (ValueError, AttributeError, TypeError):
        return False


_STOPWORDS = {
    "exam", "examination", "test", "the", "of", "for", "and", "a", "an",
    "mid", "semester", "sem", "end", "final", "assignment", "submission",
}


def _tokens(text: str) -> set[str]:
    return {
        w for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{1,}", (text or "").lower())
        if w not in _STOPWORDS
    }


def _subject_score(hint: str, subject: dict) -> float:
    """Compare a free-text subject hint against a subject's name and code."""
    hint_l = (hint or "").lower().strip()
    if not hint_l:
        return 0.0  # an empty hint must not match everything
    name_l = (subject.get("name") or "").lower()
    code_l = (subject.get("code") or "").lower()

    score = 0.0
    if code_l and code_l in hint_l:
        score += 0.5
    if name_l and (name_l in hint_l or hint_l in name_l):
        score += 0.3
    # token overlap (handles "CS201 (Data Structures)" vs "Data Structures")
    overlap = _tokens(hint) & (_tokens(name_l) | _tokens(code_l))
    if overlap:
        score += min(0.2, 0.1 * len(overlap))
    return min(score, 1.0)


def _title_score(hint: str, title: str) -> float:
    """Similarity between the notice's event hint and a title.

    Token overlap is the primary signal, but exam titles are mostly stopwords
    ("Mid Semester Examination", "End Semester Exam"), which would leave both
    token sets empty. Fall back to character-containment there.
    """
    h, t = (hint or "").lower().strip(), (title or "").lower().strip()
    if not h or not t:
        return 0.0

    a, b = _tokens(hint), _tokens(title)
    if a and b:
        overlap = len(a & b) / len(a | b)
        if overlap > 0:
            return overlap

    # No shared meaningful token (or both sides were all stopwords).
    if h in t or t in h:
        return 0.5
    return 0.0


def _calculate_match_score(change: ParsedChange, event: dict, subject: dict | None) -> float:
    """Score how well a parsed change describes an existing event."""
    score = 0.0

    if subject:
        score += 0.5 * _subject_score(change.subject_hint, subject)

    title_sim = _title_score(change.event_hint, event.get("title", ""))
    score += 0.4 * title_sim

    # Date proximity: a reschedule usually keeps the *old* date's neighbourhood.
    if change.type == "reschedule" and event.get("date"):
        try:
            event_date = event["date"]
            if isinstance(event_date, str):
                event_date = date.fromisoformat(event_date[:10])
            for d in (change.old_date, change.new_date):
                if d and abs((d - event_date).days) <= 3:
                    score += 0.2
                    break
        except Exception:
            pass

    return max(0.0, min(score, 1.0))



async def get_change_proposal(proposal_id: UUID, user_id: UUID) -> ChangeProposal | None:
    """Get a change proposal by ID."""
    async with get_db_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM change_proposals WHERE id = $1 AND user_id = $2",
            proposal_id, user_id
        )
        return ChangeProposal(**dict(row)) if row else None


async def get_pending_proposals(user_id: UUID) -> List[ChangeProposal]:
    """Get pending change proposals for a user."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT * FROM change_proposals WHERE user_id = $1 AND status = 'pending' ORDER BY created_at DESC",
            user_id
        )
        return [ChangeProposal(**dict(row)) for row in rows]


async def generate_diff(user_id: UUID, proposal: ChangeProposal) -> List[ChangeRadarDiff]:
    """Generate before/after diff for a change proposal."""
    diffs = []

    for matched in proposal.proposed_changes:
        if matched.status != "matched" or not matched.matched_event_id:
            continue

        async with get_db_connection() as conn:
            event_row = await conn.fetchrow(
                "SELECT * FROM academic_events WHERE id = $1 AND user_id = $2",
                matched.matched_event_id, user_id
            )
            if not event_row:
                continue

            subject_row = await conn.fetchrow(
                "SELECT name FROM subjects WHERE id = $1",
                event_row["subject_id"]
            )

        event = AcademicEventResponse(**dict(event_row))
        subject_name = subject_row["name"] if subject_row else "Unknown"

        changes_list = []
        impact = {}

        if matched.parsed_change.type == "reschedule" and matched.parsed_change.new_date:
            changes_list.append({
                "field": "date",
                "old": event.date.isoformat() if event.date else None,
                "new": matched.parsed_change.new_date.isoformat(),
            })
            # Calculate impact
            if event.date:
                days_change = (matched.parsed_change.new_date - event.date).days
                impact["days_change"] = days_change
                # Would check for conflicts here

        diffs.append(ChangeRadarDiff(
            event_id=event.id,
            event_title=event.title,
            subject_name=subject_name,
            changes=changes_list,
            impact=impact,
        ))

    return diffs


async def approve_changes(
    user_id: UUID,
    request: ChangeApprovalRequest,
) -> List[ChangeLogEntry]:
    """Approve and apply selected changes."""
    proposal = await get_change_proposal(request.change_proposal_id, user_id)
    if not proposal or proposal.status != "pending":
        raise ValueError("Invalid or already processed proposal")

    applied_changes = []
    change_log_entries = []

    async with get_db_transaction() as conn:
        for approval in request.approvals:
            idx = approval["parsed_change_index"]
            action = approval["action"]

            if idx >= len(proposal.proposed_changes):
                continue

            matched = proposal.proposed_changes[idx]

            if action == "approve" and matched.status == "matched" and matched.matched_event_id:
                change = matched.parsed_change

                # Apply the change
                if change.type == "reschedule" and change.new_date:
                    old_date = None
                    event_row = await conn.fetchrow(
                        "SELECT date FROM academic_events WHERE id = $1",
                        matched.matched_event_id
                    )
                    if event_row:
                        old_date = event_row["date"]
                        await conn.execute(
                            "UPDATE academic_events SET date = $1, updated_at = NOW() WHERE id = $2",
                            change.new_date, matched.matched_event_id
                        )

                    # Log the change
                    log_entry = await conn.fetchrow(
                        """
                        INSERT INTO change_log (change_proposal_id, event_id, field_changed, old_value, new_value, source_notice)
                        VALUES ($1, $2, 'date', $3, $4, $5)
                        RETURNING *
                        """,
                        proposal.id,
                        matched.matched_event_id,
                        old_date.isoformat() if old_date else None,
                        change.new_date.isoformat() if change.new_date else None,
                        proposal.notice_text,
                    )
                    change_log_entries.append(ChangeLogEntry(**dict(log_entry)))
                    applied_changes.append(matched.matched_event_id)

        # Update proposal status
        await conn.execute(
            "UPDATE change_proposals SET status = 'applied', updated_at = NOW() WHERE id = $1",
            proposal.id
        )

    # Trigger replan for affected subjects
    if applied_changes:
        # Get subject IDs from changed events
        subject_ids = []
        async with get_db_connection() as conn:
            for event_id in applied_changes:
                row = await conn.fetchrow(
                    "SELECT subject_id FROM academic_events WHERE id = $1",
                    event_id
                )
                if row:
                    subject_ids.append(row["subject_id"])

        # Replan for each affected subject
        for subject_id in set(subject_ids):
            await replan_remaining(user_id, f"Change Radar: {proposal.notice_text[:100]}")

    return change_log_entries


async def reject_proposal(proposal_id: UUID, user_id: UUID) -> bool:
    """Reject a change proposal."""
    async with get_db_transaction() as conn:
        result = await conn.execute(
            "UPDATE change_proposals SET status = 'rejected', updated_at = NOW() WHERE id = $1 AND user_id = $2 AND status = 'pending'",
            proposal_id, user_id
        )
        return result == "UPDATE 1"


async def get_change_log(user_id: UUID, limit: int = 50) -> List[ChangeLogEntry]:
    """Get change log for a user."""
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT cl.* FROM change_log cl
            JOIN change_proposals cp ON cl.change_proposal_id = cp.id
            WHERE cp.user_id = $1
            ORDER BY cl.applied_at DESC
            LIMIT $2
            """,
            user_id, limit
        )
        return [ChangeLogEntry(**dict(row)) for row in rows]
