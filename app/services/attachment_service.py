import os
import uuid

import aiofiles
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.attachment import Attachment

ALLOWED_TYPES = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "application/pdf",
    "text/plain",
    "application/zip", "application/gzip",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


async def save_attachment(
    db: AsyncSession, task_id: str, user_id: str, file: UploadFile
) -> Attachment:
    ext = os.path.splitext(file.filename or "file.bin")[1] or ".bin"
    stored_name = f"{uuid.uuid4()}{ext}"
    task_dir = os.path.join(settings.upload_dir, "tasks", str(task_id))
    os.makedirs(task_dir, exist_ok=True)
    filepath = os.path.join(task_dir, stored_name)

    contents = await file.read()
    if len(contents) > settings.max_upload_size_mb * 1024 * 1024:
        raise ValueError(f"File exceeds {settings.max_upload_size_mb}MB limit")

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(contents)

    attachment = Attachment(
        filename=file.filename or "unnamed",
        stored_path=filepath,
        content_type=file.content_type or "application/octet-stream",
        size=len(contents),
        task_id=task_id,
        uploaded_by=user_id,
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return attachment


async def get_attachment_by_id(db: AsyncSession, attachment_id: str) -> Attachment | None:
    result = await db.execute(select(Attachment).where(Attachment.id == attachment_id))
    return result.scalar_one_or_none()


async def delete_attachment_file(db: AsyncSession, attachment_id: str) -> Attachment:
    result = await db.execute(select(Attachment).where(Attachment.id == attachment_id))
    att = result.scalar_one_or_none()
    if not att:
        raise ValueError("Attachment not found")
    if os.path.exists(att.stored_path):
        os.remove(att.stored_path)
    await db.delete(att)
    await db.commit()
    return att
