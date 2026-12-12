"""Change Radar routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from uuid import UUID

from app.core.security import get_current_user_id
from app.services.change_radar_service import (
    parse_notice,
    get_change_proposal,
    get_pending_proposals,
    generate_diff,
    approve_changes,
    reject_proposal,
    get_change_log,
)
from app.schemas.change_radar import (
    ChangeProposal,
    ChangeApprovalRequest,
    ChangeRadarDiff,
    ChangeLogEntry,
)

router = APIRouter()


class NoticeParseRequest(BaseModel):
    notice_text: str


@router.post("/parse", response_model=ChangeProposal)
async def parse_notice_text(
    payload: NoticeParseRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Parse a notice text (JSON body) and create a change proposal."""
    notice_text = (payload.notice_text or "").strip()
    if not notice_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Notice text cannot be empty",
        )
    return await parse_notice(UUID(user_id), notice_text.strip())


@router.get("/proposals", response_model=List[ChangeProposal])
async def list_pending_proposals(
    user_id: str = Depends(get_current_user_id),
):
    """List pending change proposals."""
    return await get_pending_proposals(UUID(user_id))


@router.get("/proposals/{proposal_id}", response_model=ChangeProposal)
async def get_proposal(
    proposal_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get a change proposal by ID."""
    proposal = await get_change_proposal(UUID(proposal_id), UUID(user_id))
    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found",
        )
    return proposal


@router.get("/proposals/{proposal_id}/diff", response_model=List[ChangeRadarDiff])
async def get_proposal_diff(
    proposal_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get before/after diff for a change proposal."""
    proposal = await get_change_proposal(UUID(proposal_id), UUID(user_id))
    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found",
        )
    return await generate_diff(UUID(user_id), proposal)


@router.post("/proposals/{proposal_id}/approve", response_model=List[ChangeLogEntry])
async def approve_proposal_changes(
    proposal_id: str,
    request: ChangeApprovalRequest,
    user_id: str = Depends(get_current_user_id),
):
    """Approve and apply selected changes from a proposal."""
    if str(request.change_proposal_id) != proposal_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Proposal ID mismatch",
        )
    return await approve_changes(UUID(user_id), request)


@router.post("/proposals/{proposal_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
async def reject_proposal_endpoint(
    proposal_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Reject a change proposal."""
    success = await reject_proposal(UUID(proposal_id), UUID(user_id))
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found or already processed",
        )


@router.get("/log", response_model=List[ChangeLogEntry])
async def get_change_log_endpoint(
    limit: int = 50,
    user_id: str = Depends(get_current_user_id),
):
    """Get change log for the user."""
    return await get_change_log(UUID(user_id), limit)