"""Change Radar service for notice parsing and diff generation."""

import hashlib
from datetime import date
from typing import List, Optional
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
            VALUES ($1, $2, $3, $4, 'pending')
            RETURNING *
            """,
            user_id,
            notice_text,
            notice_hash,
            [c.model_dump() for c in matched_changes],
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
) -> List[MatchedChange]:
    """Match parsed changes to known events using deterministic logic."""
    matched = []

    for change in parsed_changes:
        best_match = None
        best_score = 0.0

        for event in known_events:
            score = _calculate_match_score(change, event)
            if score > best_score:
                best_score = score
                best_match = event

        status = "matched" if best_score >= 0.7 else "needs_confirmation"
        if best_score < 0.3:
            status = "no_match"

        matched.append(MatchedChange(
            parsed_change=change,
            matched_event_id=best_match["id"] if best_match else None,
            match_confidence=best_score,
            status=status,
        ))

    return matched


def _calculate_match_score(change: ParsedChange, event: dict) -> float:
    """Calculate match score between parsed change and known event."""
    score = 0.0

    # Subject hint matching (simplified - would use subject name lookup)
    if change.subject_hint.lower() in str(event.get("subject_id", "")).lower():
        score += 0.4

    # Event title similarity
    if change.event_hint.lower() in event.get("title", "").lower():
        score += 0.4

    # Date proximity for reschedule
    if change.type == "reschedule" and change.new_date and event.get("date"):
        try:
            event_date = event["date"]
            if isinstance(event_date, str):
                event_date = date.fromisoformat(event_date)
            days_diff = abs((change.new_date - event_date).days)
            if days_diff <= 3:
                score += 0.2
        except Exception:
            pass

    return min(score, 1.0)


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