from datetime import datetime

from pydantic import BaseModel, Field


class SubtaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)


class SubtaskUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=300)
    done: bool | None = None


class SubtaskResponse(BaseModel):
    id: str
    title: str
    done: bool
    task_id: str
    created_at: datetime

    class Config:
        from_attributes = True
