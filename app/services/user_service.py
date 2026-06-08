import os
import uuid

import aiofiles
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def update_user_profile(db: AsyncSession, user_id: str, full_name: str | None) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise ValueError("User not found")
    if full_name is not None:
        user.full_name = full_name
    await db.commit()
    await db.refresh(user)
    return user


async def save_avatar(db: AsyncSession, user: User, file: UploadFile) -> User:
    ext = os.path.splitext(file.filename or "avatar.png")[1] or ".png"
    filename = f"{uuid.uuid4()}{ext}"
    avatar_dir = os.path.join(settings.upload_dir, "avatars")
    os.makedirs(avatar_dir, exist_ok=True)
    filepath = os.path.join(avatar_dir, filename)

    contents = await file.read()
    async with aiofiles.open(filepath, "wb") as f:
        await f.write(contents)

    user.avatar_url = f"/uploads/avatars/{filename}"
    await db.commit()
    await db.refresh(user)
    return user


async def delete_avatar(db: AsyncSession, user: User) -> User:
    if user.avatar_url:
        filepath = os.path.join(settings.upload_dir, user.avatar_url.lstrip("/"))
        if os.path.exists(filepath):
            os.remove(filepath)
        user.avatar_url = None
        await db.commit()
        await db.refresh(user)
    return user
