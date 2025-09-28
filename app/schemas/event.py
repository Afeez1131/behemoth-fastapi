from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime
from typing import Optional, List
from app.models.event import EventStatus
from app.schemas.user import UserResponse
from datetime import timezone


class EventBase(BaseModel):
    title: str
    description: Optional[str] = None
    date: datetime
    location: Optional[str] = None


class EventCreate(EventBase):

    @field_validator('date')
    @classmethod
    def validate_event_date(cls, v: datetime) -> datetime:
        now = datetime.now(timezone.utc)

        # Handle timezone comparison
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        else:
            v = v.astimezone(timezone.utc)

        if v <= now:
            raise ValueError('Event date must be in the future')
        return v


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    date: Optional[datetime] = None
    location: Optional[str] = None
    status: Optional[EventStatus] = None


class EventResponse(EventBase):
    id: int
    status: EventStatus
    # owner_id: int
    created_at: datetime
    updated_at: datetime
    owner: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    events: List[EventResponse]
    total: int
    skip: int
    limit: int