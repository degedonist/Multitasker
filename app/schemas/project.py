from datetime import datetime

from pydantic import BaseModel, Field

from app.models.project import ProjectRole


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None


class ProjectMemberResponse(BaseModel):
    user_id: str
    username: str
    email: str
    full_name: str
    avatar_url: str | None = None
    role: ProjectRole
    joined_at: datetime

    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str | None = None
    owner_id: str
    owner_username: str = ""
    created_at: datetime
    updated_at: datetime
    member_count: int = 0
    task_count: int = 0

    class Config:
        from_attributes = True


class ProjectMemberAdd(BaseModel):
    user_id: str
    role: ProjectRole = ProjectRole.member


class ProjectRoleUpdate(BaseModel):
    role: ProjectRole
