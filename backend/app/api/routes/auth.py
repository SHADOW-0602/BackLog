"""Authentication routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from app.core.database import get_supabase
from app.core.security import get_current_user_id
from app.core.logging import get_logger
from app.schemas.common import SuccessResponse
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse

router = APIRouter()
logger = get_logger(__name__)


class SignupRequest(ProfileCreate):
    password: str


class LoginRequest(ProfileCreate):
    password: str


@router.post("/signup", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    payload: SignupRequest,
    supabase=Depends(get_supabase),
):
    """Sign up a new user (JSON body)."""
    try:
        user = await supabase.auth.admin.create_user({
            "email": payload.email,
            "password": payload.password,
            "email_confirm": True,
            "user_metadata": {"full_name": payload.full_name} if payload.full_name else {},
        })

        user_id = user.get("id")
        if not user_id:
            raise HTTPException(status_code=400, detail="Failed to create user")

        rows = (await supabase.table("profiles").insert({
            "id": user_id,
            "email": payload.email,
            "full_name": payload.full_name,
        }).execute()).data

        if not rows:
            raise HTTPException(status_code=500, detail="Failed to create profile")

        return ProfileResponse(**rows[0])

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"signup failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login")
async def login(
    payload: LoginRequest,
    supabase=Depends(get_supabase),
):
    """Sign in a user (JSON body)."""
    try:
        session = await supabase.auth.sign_in_with_password({
            "email": payload.email,
            "password": payload.password,
        })
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not session.get("access_token"):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return {
        "access_token": session["access_token"],
        "refresh_token": session.get("refresh_token"),
        "token_type": "bearer",
        "user": session.get("user", {}),
    }


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    supabase=Depends(get_supabase),
    user_id: str = Depends(get_current_user_id),
):
    """Sign out the current user."""
    await supabase.auth.sign_out()
    return SuccessResponse(message="Logged out successfully")


@router.get("/me", response_model=ProfileResponse)
async def get_current_user_endpoint(
    user_id: str = Depends(get_current_user_id),
    supabase=Depends(get_supabase),
):
    """Get current user profile."""
    response = await supabase.table("profiles").select("*").eq("id", user_id).execute()

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    return ProfileResponse(**response.data[0])


@router.patch("/me", response_model=ProfileResponse)
async def update_profile(
    update: ProfileUpdate,
    user_id: str = Depends(get_current_user_id),
    supabase=Depends(get_supabase),
):
    """Update current user profile."""
    update_data = update.model_dump(exclude_unset=True)

    response = await supabase.table("profiles").update(update_data).eq("id", user_id).execute()

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    return ProfileResponse(**response.data[0])