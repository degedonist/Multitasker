from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import get_cached_permission, set_cached_permission
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.project import ProjectMember, ProjectRole
from app.schemas.auth import TokenData


async def check_project_permission(
    project_id: str,
    required_roles: list[ProjectRole],
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> str:
    cached_role = get_cached_permission(token.user_id, project_id)
    if cached_role and ProjectRole(cached_role) in required_roles:
        return cached_role

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == token.user_id,
        )
    )
    member = result.scalar_one_or_none()

    # Also check if user is owner (always full access)
    from app.models.project import Project

    result = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == token.user_id))
    project = result.scalar_one_or_none()
    if project:
        set_cached_permission(token.user_id, project_id, ProjectRole.owner.value)
        return ProjectRole.owner.value

    if member is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this project")

    set_cached_permission(token.user_id, project_id, member.role.value)

    if member.role not in required_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{member.role.value}' not in required: {[r.value for r in required_roles]}",
        )

    return member.role.value
