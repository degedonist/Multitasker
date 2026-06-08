
from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.auth import TokenData
from app.schemas.user import UserProfileResponse, UserUpdateRequest
from app.services import user_service

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me")
async def get_profile(
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await user_service.get_user_by_id(db, token.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserProfileResponse(
        id=str(user.id),
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        avatar_url=user.avatar_url,
        created_at=user.created_at,
    )


@router.patch("/me")
async def update_profile(
    body: UserUpdateRequest,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        user = await user_service.update_user_profile(db, token.user_id, body.full_name)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return UserProfileResponse(
        id=str(user.id),
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        avatar_url=user.avatar_url,
        created_at=user.created_at,
    )


ALLOWED_AVATAR_TYPES = {"image/jpeg", "image/png", "image/webp"}


@router.post("/me/avatar")
async def upload_avatar(
    file: UploadFile,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if file.content_type not in ALLOWED_AVATAR_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported type: {file.content_type}")

    contents = await file.read()
    if len(contents) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_size_mb}MB",
        )
    await file.seek(0)

    user = await user_service.get_user_by_id(db, token.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user = await user_service.save_avatar(db, user, file)
    return {"avatar_url": user.avatar_url}


@router.delete("/me/avatar")
async def delete_avatar(
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await user_service.get_user_by_id(db, token.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user = await user_service.delete_avatar(db, user)
    return {"avatar_url": None}
