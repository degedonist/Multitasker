import os

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import check_project_permission
from app.models.project import ProjectRole
from app.schemas.attachment import AttachmentResponse
from app.schemas.auth import TokenData
from app.services import attachment_service, task_service

router = APIRouter(prefix="/api/v1", tags=["attachments"])


async def _get_task_project(task_id: str, db: AsyncSession) -> str:
    task = await task_service.get_task_by_id(db, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return str(task.project_id)


@router.post("/tasks/{task_id}/attachments", status_code=201)
async def upload_attachment(
    task_id: str,
    file: UploadFile,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pid = await _get_task_project(task_id, db)
    await check_project_permission(pid, [ProjectRole.owner, ProjectRole.admin, ProjectRole.member], token, db)
    try:
        att = await attachment_service.save_attachment(db, task_id, token.user_id, file)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return AttachmentResponse(
        id=str(att.id),
        filename=att.filename,
        content_type=att.content_type,
        size=att.size,
        task_id=str(att.task_id),
        uploaded_by=str(att.uploaded_by),
        created_at=att.created_at,
    )


@router.delete("/attachments/{attachment_id}", status_code=204)
async def delete_attachment(
    attachment_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    att = await attachment_service.get_attachment_by_id(db, attachment_id)
    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")

    pid = await _get_task_project(str(att.task_id), db)
    await check_project_permission(pid, [ProjectRole.owner, ProjectRole.admin], token, db)

    await attachment_service.delete_attachment_file(db, attachment_id)


@router.get("/attachments/{attachment_id}/download")
async def download_attachment(
    attachment_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    att = await attachment_service.get_attachment_by_id(db, attachment_id)
    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")

    pid = await _get_task_project(str(att.task_id), db)
    await check_project_permission(pid, list(ProjectRole), token, db)

    if not os.path.exists(att.stored_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")

    return FileResponse(
        path=att.stored_path,
        filename=att.filename,
        media_type=att.content_type,
    )
