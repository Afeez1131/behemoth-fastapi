from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from app.models.task import TaskStatus
from app.schemas.event import EventResponse


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    is_completed: Optional[bool] = None


class TaskResponse(TaskBase):
    id: int
    status: TaskStatus
    is_completed: bool
    event: EventResponse
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)