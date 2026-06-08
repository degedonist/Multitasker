from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import check_project_permission
from app.models.project import ProjectRole
from app.schemas.auth import TokenData
from app.schemas.subtask import SubtaskCreate, SubtaskResponse, SubtaskUpdate
from app.services import subtask_service, task_service

router = APIRouter(prefix="/api/v1/tasks/{task_id}/subtasks", tags=["subtasks"])


async def _get_task_project(task_id: str, db: AsyncSession) -> str:
    task = await task_service.get_task_by_id(db, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return str(task.project_id)


@router.get("/")
async def list_subtasks(
    task_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pid = await _get_task_project(task_id, db)
    await check_project_permission(pid, list(ProjectRole), token, db)
    subtasks = await subtask_service.get_subtasks(db, task_id)
    return [SubtaskResponse(
        id=str(s.id), title=s.title, done=s.done,
        task_id=str(s.task_id), created_at=s.created_at,
    ) for s in subtasks]


@router.post("/", status_code=201)
async def create_subtask(
    task_id: str,
    body: SubtaskCreate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pid = await _get_task_project(task_id, db)
    await check_project_permission(pid, [ProjectRole.owner, ProjectRole.admin, ProjectRole.member], token, db)
    st = await subtask_service.create_subtask(db, task_id, body.title)
    return SubtaskResponse(
        id=str(st.id), title=st.title, done=st.done,
        task_id=str(st.task_id), created_at=st.created_at,
    )


@router.patch("/{subtask_id}")
async def update_subtask(
    task_id: str,
    subtask_id: str,
    body: SubtaskUpdate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pid = await _get_task_project(task_id, db)
    await check_project_permission(pid, [ProjectRole.owner, ProjectRole.admin, ProjectRole.member], token, db)
    try:
        st = await subtask_service.update_subtask(db, subtask_id, body.title, body.done)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return SubtaskResponse(
        id=str(st.id), title=st.title, done=st.done,
        task_id=str(st.task_id), created_at=st.created_at,
    )


@router.delete("/{subtask_id}", status_code=204)
async def delete_subtask(
    task_id: str,
    subtask_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pid = await _get_task_project(task_id, db)
    await check_project_permission(pid, [ProjectRole.owner, ProjectRole.admin], token, db)
    await subtask_service.delete_subtask(db, subtask_id)
