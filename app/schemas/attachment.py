from datetime import datetime

from pydantic import BaseModel


class AttachmentResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    size: int
    task_id: str
    uploaded_by: str
    created_at: datetime

    class Config:
        from_attributes = True
