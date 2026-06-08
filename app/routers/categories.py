from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import check_project_permission
from app.models.project import ProjectRole
from app.schemas.auth import TokenData
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.services import category_service

router = APIRouter(prefix="/api/v1/projects/{project_id}/categories", tags=["categories"])


@router.get("/")
async def list_categories(
    project_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, list(ProjectRole), token, db)
    cats = await category_service.get_categories(db, project_id)
    result = []
    for c in cats:
        tc = await category_service.get_category_task_count(db, str(c.id))
        result.append(CategoryResponse(
            id=str(c.id),
            name=c.name,
            color=c.color,
            project_id=str(c.project_id),
            created_at=c.created_at,
            task_count=tc,
        ))
    return result


@router.post("/", status_code=201)
async def create_category(
    project_id: str,
    body: CategoryCreate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    cat = await category_service.create_category(db, project_id, body.name, body.color)
    return CategoryResponse(
        id=str(cat.id),
        name=cat.name,
        color=cat.color,
        project_id=str(cat.project_id),
        created_at=cat.created_at,
    )


@router.put("/{category_id}")
async def update_category(
    project_id: str,
    category_id: str,
    body: CategoryUpdate,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    try:
        cat = await category_service.update_category(db, category_id, body.name, body.color)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return CategoryResponse(
        id=str(cat.id),
        name=cat.name,
        color=cat.color,
        project_id=str(cat.project_id),
        created_at=cat.created_at,
    )


@router.delete("/{category_id}", status_code=204)
async def delete_category(
    project_id: str,
    category_id: str,
    token: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _=Depends(lambda: None),
):
    await check_project_permission(project_id, [ProjectRole.owner, ProjectRole.admin], token, db)
    await category_service.delete_category(db, category_id)
