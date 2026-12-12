"""Authentication routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.core.database import get_supabase
from app.core.security import jwt_handler, get_current_user_id
from app.schemas.common import SuccessResponse, ErrorResponse
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse

router = APIRouter()


@router.post("/signup", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    email: str,
    password: str,
    full_name: str = None,
    supabase: Client = Depends(get_supabase),
):
    """Sign up a new user."""
    try:
        # Create auth user
        auth_response = supabase.auth.admin.create_user({
            "email": email,
            "password": password,
            "email_confirm": True,
            "user_metadata": {"full_name": full_name} if full_name else {},
        })

        if not auth_response.user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create user",
            )

        user_id = auth_response.user.id

        # Create profile
        profile_data = ProfileCreate()
        profile_response = supabase.table("profiles").insert({
            "id": user_id,
            "email": email,
            "full_name": full_name,
        }).execute()

        if not profile_response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create profile",
            )

        return ProfileResponse(**profile_response.data[0])

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/login")
async def login(
    email: str,
    password: str,
    supabase: Client = Depends(get_supabase),
):
    """Sign in a user."""
    try:
        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password,
        })

        if not response.session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user": {
                "id": response.user.id,
                "email": response.user.email,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    supabase: Client = Depends(get_supabase),
    user_id: str = Depends(get_current_user_id),
):
    """Sign out the current user."""
    try:
        supabase.auth.sign_out()
        return SuccessResponse(message="Logged out successfully")
    except Exception:
        return SuccessResponse(message="Logged out")


@router.get("/me", response_model=ProfileResponse)
async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    supabase: Client = Depends(get_supabase),
):
    """Get current user profile."""
    response = supabase.table("profiles").select("*").eq("id", user_id).single().execute()

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    return ProfileResponse(**response.data)


@router.patch("/me", response_model=ProfileResponse)
async def update_profile(
    update: ProfileUpdate,
    user_id: str = Depends(get_current_user_id),
    supabase: Client = Depends(get_supabase),
):
    """Update current user profile."""
    update_data = update.model_dump(exclude_unset=True)

    response = supabase.table("profiles").update(update_data).eq("id", user_id).execute()

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    return ProfileResponse(**response.data[0])