from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import datetime
from app.common.dependencies import get_current_user, require_admin, get_db
from app.models import Task
from app.models.user import User
from app.models.event import Event, EventStatus
from app.schemas.event import EventCreate, EventUpdate, EventResponse, EventListResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func

from app.schemas.task import TaskCreate, TaskResponse

router = APIRouter()


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
        event: EventCreate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Create a new event (authenticated users only)."""
    print(f'owner id: {current_user.id}')
    db_event = Event(
        **event.model_dump(),
        owner_id=current_user.id
    )
    db.add(db_event)
    await db.commit()
    await db.refresh(db_event)
    return db_event


@router.get("/", response_model=EventListResponse)
async def list_events(
        skip: int = Query(0, ge=0, description="Number of events to skip"),
        limit: int = Query(10, ge=1, le=100, description="Number of events to return"),
        search: Optional[str] = Query(None, description="Search events by title"),
        status: Optional[EventStatus] = Query(None, description="Filter by event status"),
        start_date: Optional[datetime] = Query(None, description="Filter events from this date"),
        end_date: Optional[datetime] = Query(None, description="Filter events until this date"),
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """List events with filtering and pagination."""
    stmt = select(Event).options(selectinload(Event.owner))

    # Role-based filtering: users see only their events, admins see all
    if not current_user.is_admin:
        stmt = stmt.where(Event.owner_id == current_user.id)

    # Search by title (case-insensitive)
    if search:
        stmt = stmt.where(Event.title.ilike(f"%{search}%"))

    # Filter by status
    if status:
        stmt = stmt.where(Event.status == status)

    # Filter by date range
    if start_date:
        stmt = stmt.where(Event.date >= start_date)

    if end_date:
        stmt = stmt.where(Event.date <= end_date)

    # Get total count before pagination
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()

    # Apply ordering and pagination
    stmt = stmt.order_by(Event.date.desc()).offset(skip).limit(limit)

    # Execute the query
    result = await db.execute(stmt)
    events = result.scalars().all()

    return {
        "events": events,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
        event_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Get a specific event."""
    stmt = select(Event).options(selectinload(Event.owner)).where(Event.id == event_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Check permissions: users can only view their own events, admins can view all
    if not current_user.is_admin and event.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this event"
        )
    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
        event_id: int,
        event_update: EventUpdate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Update an event."""
    stmt = select(Event).options(selectinload(Event.owner)).where(Event.id == event_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Permission check: only event owner or admin can update
    if not current_user.is_admin and event.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this event"
        )

    # Update only provided fields
    update_data = event_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()
    await db.refresh(event)
    return event


@router.patch("/{event_id}/status", response_model=EventResponse)
async def update_event_status(
        event_id: int,
        event_status: EventStatus,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(require_admin)  # Admin only
):
    """Update event status (admin only)."""
    stmt = select(Event).options(selectinload(Event.owner)).where(Event.id == event_id)
    # stmt = select(Event).filter(Event.id == event_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    event.status = event_status
    await db.commit()
    await db.refresh(event)
    return event


@router.delete("/{event_id}")
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an event."""
    results = await db.execute(select(Event).filter(Event.id == event_id))
    event = results.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Permission check: only event owner or admin can delete
    if not current_user.is_admin and event.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this event"
        )

    await db.delete(event)
    await db.commit()
    return {"message": "Event deleted successfully"}


@router.post("/{event_id}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
        event_id: int,
        task: TaskCreate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Create a new task for an event."""
    # Check if event exists and user has permission
    stmt = select(Event).options(selectinload(Event.owner)).where(Event.id == event_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Only event owner or admin can create tasks
    if not current_user.is_admin and event.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to create tasks for this event"
        )

    db_task = Task(
        **task.model_dump(),
        event_id=event_id
    )

    db.add(db_task)
    await db.commit()
    await db.refresh(db_task)

    stmt = select(Task).options(selectinload(Task.event)).where(Task.id == db_task.id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    return task


@router.get("/{event_id}/tasks", response_model=List[TaskResponse])
async def list_event_tasks(
        event_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """List all tasks for a specific event."""
    # Check if event exists and user has permission
    stmt = select(Event).options(selectinload(Event.owner)).where(Event.id == event_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Only event owner or admin can view tasks
    if not current_user.is_admin and event.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view tasks for this event"
        )
    stmt = (
        select(Task)
        .options(selectinload(Task.event))  # Eager load event relationship
        .where(Task.event_id == event_id)
        .order_by(Task.created_at.desc())
    )
    result = await db.execute(stmt)
    tasks = result.scalars().all()
    return tasks