from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import check_project_permission
from app.models.project import ProjectRole
from app.schemas.auth import TokenData
from app.schemas.project import (
    ProjectCreate,
    ProjectMemberAdd,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectRoleUpdate,
    ProjectUpdate,
)
from app.services import project_service

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.get("/")
async def list_projects(
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    projects = await project_service.get_user_projects(db, token.user_id)
    results = []
    for p in projects:
        mc, tc = await project_service.get_project_stats(db, str(p.id))
        user = await project_service.get_project_by_id(db, str(p.id))
        owner_name = user.owner.full_name if user and user.owner else ""
        results.append(ProjectResponse(
            id=str(p.id),
            name=p.name,
            description=p.description,
            owner_id=str(p.owner_id),
            owner_username=owner_name,
            created_at=p.created_at,
            updated_at=p.updated_at,
            member_count=mc,
            task_count=tc,
        ))
    return results


@router.post("/", status_code=201)
async def create_project(
    body: ProjectCreate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await project_service.create_project(db, body.name, body.description, token.user_id)
    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        owner_id=str(project.owner_id),
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, list(ProjectRole), token, db)
    project = await project_service.get_project_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    mc, tc = await project_service.get_project_stats(db, project_id)
    owner_name = project.owner.full_name if project.owner else ""
    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        owner_id=str(project.owner_id),
        owner_username=owner_name,
        created_at=project.created_at,
        updated_at=project.updated_at,
        member_count=mc,
        task_count=tc,
    )


@router.put("/{project_id}")
async def update_project(
    project_id: str,
    body: ProjectUpdate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    try:
        project = await project_service.update_project(db, project_id, body.name, body.description)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        owner_id=str(project.owner_id),
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner], token, db)
    await project_service.delete_project(db, project_id)


@router.get("/{project_id}/members")
async def list_members(
    project_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, list(ProjectRole), token, db)
    members = await project_service.get_project_members(db, project_id)
    return [ProjectMemberResponse(**m) for m in members]


@router.post("/{project_id}/members", status_code=201)
async def add_member(
    project_id: str,
    body: ProjectMemberAdd,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    try:
        member = await project_service.add_member(db, project_id, body.user_id, body.role)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    return {"id": str(member.id), "user_id": body.user_id, "role": body.role.value}


@router.patch("/{project_id}/members/{user_id}")
async def update_member_role(
    project_id: str,
    user_id: str,
    body: ProjectRoleUpdate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    try:
        member = await project_service.update_member_role(db, project_id, user_id, body.role)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return {"id": str(member.id), "user_id": user_id, "role": body.role.value}


@router.delete("/{project_id}/members/{user_id}", status_code=204)
async def remove_member(
    project_id: str,
    user_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    await project_service.remove_member(db, project_id, user_id)
