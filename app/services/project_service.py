
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.cache import invalidate_permission_cache
from app.models.project import Project, ProjectMember, ProjectRole
from app.models.task import Task
from app.models.user import User


async def create_project(db: AsyncSession, name: str, description: str | None, owner_id: str) -> Project:
    project = Project(name=name, description=description, owner_id=owner_id)
    db.add(project)
    await db.flush()
    await db.refresh(project)

    member = ProjectMember(project_id=project.id, user_id=owner_id, role=ProjectRole.owner)
    db.add(member)
    await db.commit()
    await db.refresh(project)
    return project


async def get_user_projects(db: AsyncSession, user_id: str) -> list[Project]:
    result = await db.execute(
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user_id)
        .order_by(Project.created_at.desc())
    )
    return list(result.scalars().all())


async def get_project_by_id(db: AsyncSession, project_id: str) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id).options(joinedload(Project.owner))
    )
    return result.scalar_one_or_none()


async def update_project(db: AsyncSession, project_id: str, name: str | None, description: str | None) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise ValueError("Project not found")
    if name is not None:
        project.name = name
    if description is not None:
        project.description = description
    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project_id: str) -> None:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project:
        await db.delete(project)
        await db.commit()


async def add_member(
    db: AsyncSession, project_id: str, user_id: str, role: ProjectRole,
) -> ProjectMember:
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
    )
    if result.scalar_one_or_none():
        raise ValueError("User is already a member")

    member = ProjectMember(project_id=project_id, user_id=user_id, role=role)
    db.add(member)
    await db.commit()
    await db.refresh(member)
    return member


async def remove_member(db: AsyncSession, project_id: str, user_id: str) -> None:
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
    )
    member = result.scalar_one_or_none()
    if member:
        await db.delete(member)
        await db.commit()
    invalidate_permission_cache(user_id, project_id)


async def update_member_role(db: AsyncSession, project_id: str, user_id: str, role: ProjectRole) -> ProjectMember:
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise ValueError("Member not found")
    if member.role == ProjectRole.owner:
        raise ValueError("Cannot change owner role")
    member.role = role
    await db.commit()
    await db.refresh(member)
    invalidate_permission_cache(user_id, project_id)
    return member


async def get_project_members(db: AsyncSession, project_id: str) -> list[dict]:
    result = await db.execute(
        select(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at)
    )
    members = []
    for pm, user in result.all():
        members.append({
            "user_id": str(user.id),
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "avatar_url": user.avatar_url,
            "role": pm.role,
            "joined_at": pm.joined_at,
        })
    return members


async def get_project_stats(db: AsyncSession, project_id: str) -> tuple[int, int]:
    member_count = await db.scalar(
        select(func.count(ProjectMember.id)).where(ProjectMember.project_id == project_id)
    )
    task_count = await db.scalar(
        select(func.count(Task.id)).where(Task.project_id == project_id, Task.deleted_at.is_(None))
    )
    return member_count or 0, task_count or 0
