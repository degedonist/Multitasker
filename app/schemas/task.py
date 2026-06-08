from datetime import datetime

from pydantic import BaseModel, Field

from app.models.task import TaskStatus


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: str | None = None
    status: TaskStatus = TaskStatus.todo
    priority: int = Field(default=0, ge=0, le=5)
    category_id: str | None = None
    assignee_id: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=300)
    description: str | None = None
    status: TaskStatus | None = None
    priority: int | None = Field(None, ge=0, le=5)
    category_id: str | None = None
    assignee_id: str | None = None


class SubtaskBrief(BaseModel):
    id: str
    title: str
    done: bool

    class Config:
        from_attributes = True


class AttachmentBrief(BaseModel):
    id: str
    filename: str
    content_type: str
    size: int
    created_at: datetime

    class Config:
        from_attributes = True


class TaskResponse(BaseModel):
    id: str
    title: str
    description: str | None = None
    status: TaskStatus
    priority: int
    project_id: str
    category_id: str | None = None
    assignee_id: str | None = None
    assignee_name: str | None = None
    created_by: str
    created_by_name: str = ""
    created_at: datetime
    updated_at: datetime
    subtasks: list[SubtaskBrief] = []
    attachments: list[AttachmentBrief] = []

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    page: int
    size: int
    pages: int
