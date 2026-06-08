from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.subtask import Subtask


async def create_subtask(db: AsyncSession, task_id: str, title: str) -> Subtask:
    st = Subtask(title=title, task_id=task_id)
    db.add(st)
    await db.commit()
    await db.refresh(st)
    return st


async def get_subtasks(db: AsyncSession, task_id: str) -> list[Subtask]:
    result = await db.execute(
        select(Subtask).where(Subtask.task_id == task_id).order_by(Subtask.created_at)
    )
    return list(result.scalars().all())


async def get_subtask_by_id(db: AsyncSession, subtask_id: str) -> Subtask | None:
    result = await db.execute(select(Subtask).where(Subtask.id == subtask_id))
    return result.scalar_one_or_none()


async def update_subtask(
    db: AsyncSession, subtask_id: str, title: str | None, done: bool | None
) -> Subtask:
    result = await db.execute(select(Subtask).where(Subtask.id == subtask_id))
    st = result.scalar_one_or_none()
    if not st:
        raise ValueError("Subtask not found")
    if title is not None:
        st.title = title
    if done is not None:
        st.done = done
    await db.commit()
    await db.refresh(st)
    return st


async def delete_subtask(db: AsyncSession, subtask_id: str) -> None:
    result = await db.execute(select(Subtask).where(Subtask.id == subtask_id))
    st = result.scalar_one_or_none()
    if st:
        await db.delete(st)
        await db.commit()
