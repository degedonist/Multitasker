from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.task import Task


async def create_category(db: AsyncSession, project_id: str, name: str, color: str) -> Category:
    cat = Category(name=name, color=color, project_id=project_id)
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return cat


async def get_categories(db: AsyncSession, project_id: str) -> list[Category]:
    result = await db.execute(
        select(Category).where(Category.project_id == project_id).order_by(Category.name)
    )
    return list(result.scalars().all())


async def get_category_by_id(db: AsyncSession, category_id: str) -> Category | None:
    result = await db.execute(select(Category).where(Category.id == category_id))
    return result.scalar_one_or_none()


async def update_category(db: AsyncSession, category_id: str, name: str | None, color: str | None) -> Category:
    result = await db.execute(select(Category).where(Category.id == category_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise ValueError("Category not found")
    if name is not None:
        cat.name = name
    if color is not None:
        cat.color = color
    await db.commit()
    await db.refresh(cat)
    return cat


async def delete_category(db: AsyncSession, category_id: str) -> None:
    result = await db.execute(select(Category).where(Category.id == category_id))
    cat = result.scalar_one_or_none()
    if cat:
        await db.delete(cat)
        await db.commit()


async def get_category_task_count(db: AsyncSession, category_id: str) -> int:
    count = await db.scalar(
        select(func.count(Task.id)).where(
            Task.category_id == category_id, Task.deleted_at.is_(None)
        )
    )
    return count or 0
