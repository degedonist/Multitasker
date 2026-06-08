from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.task import Task, TaskStatus
from app.models.user import User


async def create_task(
    db: AsyncSession,
    project_id: str,
    title: str,
    description: str | None,
    status: TaskStatus,
    priority: int,
    category_id: str | None,
    assignee_id: str | None,
    created_by: str,
) -> Task:
    task = Task(
        title=title,
        description=description,
        status=status,
        priority=priority,
        project_id=project_id,
        category_id=category_id,
        assignee_id=assignee_id,
        created_by=created_by,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def get_tasks(
    db: AsyncSession,
    project_id: str,
    page: int = 1,
    size: int = 20,
    status: TaskStatus | None = None,
    priority: int | None = None,
    category_id: str | None = None,
    assignee_id: str | None = None,
    search: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> tuple[list[Task], int]:
    query = select(Task).where(Task.project_id == project_id, Task.deleted_at.is_(None))
    count_query = select(func.count(Task.id)).where(Task.project_id == project_id, Task.deleted_at.is_(None))

    if status:
        query = query.where(Task.status == status)
        count_query = count_query.where(Task.status == status)
    if priority is not None:
        query = query.where(Task.priority == priority)
        count_query = count_query.where(Task.priority == priority)
    if category_id:
        query = query.where(Task.category_id == category_id)
        count_query = count_query.where(Task.category_id == category_id)
    if assignee_id:
        query = query.where(Task.assignee_id == assignee_id)
        count_query = count_query.where(Task.assignee_id == assignee_id)
    if search:
        like = f"%{search}%"
        query = query.where(Task.title.ilike(like))
        count_query = count_query.where(Task.title.ilike(like))

    total = await db.scalar(count_query) or 0

    sort_col = getattr(Task, sort_by, Task.created_at)
    if sort_order == "asc":
        query = query.order_by(sort_col.asc())
    else:
        query = query.order_by(sort_col.desc())

    query = query.options(
        joinedload(Task.subtasks),
        joinedload(Task.attachments),
        joinedload(Task.assignee),
        joinedload(Task.creator),
    ).offset((page - 1) * size).limit(size)

    result = await db.execute(query)
    tasks = list(result.unique().scalars().all())
    return tasks, total


async def get_task_by_id(db: AsyncSession, task_id: str) -> Task | None:
    result = await db.execute(
        select(Task)
        .where(Task.id == task_id, Task.deleted_at.is_(None))
        .options(
            joinedload(Task.subtasks),
            joinedload(Task.attachments),
            joinedload(Task.assignee),
            joinedload(Task.creator),
        )
    )
    return result.unique().scalar_one_or_none()


async def update_task(
    db: AsyncSession,
    task_id: str,
    title: str | None,
    description: str | None,
    status: TaskStatus | None,
    priority: int | None,
    category_id: str | None,
    assignee_id: str | None,
) -> Task:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise ValueError("Task not found")
    if title is not None:
        task.title = title
    if description is not None:
        task.description = description
    if status is not None:
        task.status = status
    if priority is not None:
        task.priority = priority
    if category_id is not None:
        task.category_id = category_id
    if assignee_id is not None:
        task.assignee_id = assignee_id
    await db.commit()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task_id: str) -> None:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task:
        task.deleted_at = datetime.now(UTC)
        await db.commit()


async def get_user_name(db: AsyncSession, user_id: str | None) -> str:
    if not user_id:
        return ""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    return user.full_name if user else ""
