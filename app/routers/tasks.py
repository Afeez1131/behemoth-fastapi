from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.common.dependencies import get_current_user, get_db
from app.models.user import User
from app.models.task import Task
from app.schemas.task import TaskResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload


router = APIRouter()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
        task_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Get a specific task."""
    stmt = select(Task).options(selectinload(Task.event)).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return task
