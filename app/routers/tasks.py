import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import check_project_permission
from app.models.project import ProjectRole
from app.models.task import TaskStatus
from app.schemas.auth import TokenData
from app.schemas.task import TaskCreate, TaskListResponse, TaskResponse, TaskUpdate
from app.services import task_service

router = APIRouter(prefix="/api/v1/projects/{project_id}/tasks", tags=["tasks"])


@router.get("/")
async def list_tasks(
    project_id: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: TaskStatus | None = None,
    priority: int | None = Query(None, ge=0, le=5),
    category_id: str | None = None,
    assignee_id: str | None = None,
    search: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, list(ProjectRole), token, db)
    tasks, total = await task_service.get_tasks(
        db, project_id, page, size, status, priority,
        category_id, assignee_id, search, sort_by, sort_order,
    )
    items = []
    for t in tasks:
        assignee_name = await task_service.get_user_name(db, str(t.assignee_id) if t.assignee_id else None)
        created_by_name = await task_service.get_user_name(db, str(t.created_by))
        items.append(TaskResponse(
            id=str(t.id),
            title=t.title,
            description=t.description,
            status=t.status,
            priority=t.priority,
            project_id=str(t.project_id),
            category_id=str(t.category_id) if t.category_id else None,
            assignee_id=str(t.assignee_id) if t.assignee_id else None,
            assignee_name=assignee_name,
            created_by=str(t.created_by),
            created_by_name=created_by_name,
            created_at=t.created_at,
            updated_at=t.updated_at,
            subtasks=[{"id": str(s.id), "title": s.title, "done": s.done} for s in t.subtasks],
            attachments=[{"id": str(a.id), "filename": a.filename, "content_type": a.content_type, "size": a.size, "created_at": a.created_at} for a in t.attachments],
        ))
    return TaskListResponse(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=math.ceil(total / size) if total > 0 else 1,
    )


@router.post("/", status_code=201)
async def create_task(
    project_id: str,
    body: TaskCreate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin, ProjectRole.member], token, db)
    task = await task_service.create_task(
        db, project_id, body.title, body.description, body.status,
        body.priority, body.category_id, body.assignee_id, token.user_id,
    )
    return TaskResponse(
        id=str(task.id),
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        project_id=str(task.project_id),
        category_id=str(task.category_id) if task.category_id else None,
        assignee_id=str(task.assignee_id) if task.assignee_id else None,
        created_by=str(task.created_by),
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("/{task_id}")
async def get_task(
    project_id: str,
    task_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, list(ProjectRole), token, db)
    task = await task_service.get_task_by_id(db, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    assignee_name = await task_service.get_user_name(db, str(task.assignee_id) if task.assignee_id else None)
    created_by_name = await task_service.get_user_name(db, str(task.created_by))
    return TaskResponse(
        id=str(task.id),
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        project_id=str(task.project_id),
        category_id=str(task.category_id) if task.category_id else None,
        assignee_id=str(task.assignee_id) if task.assignee_id else None,
        assignee_name=assignee_name,
        created_by=str(task.created_by),
        created_by_name=created_by_name,
        created_at=task.created_at,
        updated_at=task.updated_at,
        subtasks=[{"id": str(s.id), "title": s.title, "done": s.done} for s in task.subtasks],
        attachments=[{"id": str(a.id), "filename": a.filename, "content_type": a.content_type, "size": a.size, "created_at": a.created_at} for a in task.attachments],
    )


@router.put("/{task_id}")
async def update_task(
    project_id: str,
    task_id: str,
    body: TaskUpdate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin, ProjectRole.member], token, db)
    try:
        task = await task_service.update_task(
            db, task_id, body.title, body.description, body.status,
            body.priority, body.category_id, body.assignee_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return TaskResponse(
        id=str(task.id),
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        project_id=str(task.project_id),
        category_id=str(task.category_id) if task.category_id else None,
        assignee_id=str(task.assignee_id) if task.assignee_id else None,
        created_by=str(task.created_by),
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    project_id: str,
    task_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    await task_service.delete_task(db, task_id)
