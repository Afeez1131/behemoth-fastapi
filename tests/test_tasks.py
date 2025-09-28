import pytest
import pytest_asyncio
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Task, User, TaskStatus, Event

from app.core.settings import get_settings

settings = get_settings()
BASE_URL = settings.BASE_URL

TASK_URL = f"{BASE_URL}/api/events/"

class TestTaskRoutes:
    """Test suite for event routes."""

    @pytest_asyncio.fixture
    async def sample_events(self, db_session: AsyncSession, sample_event: Event, admin_event: Event):
        """Create sample tasks for testing."""
        tasks = [
            Task(
                title="Clean chair",
                description="description for task",
                status=TaskStatus.COMPLETED,
                event_id=sample_event.id
            ),
            Task(
                title="Clean tables",
                description="description for task",
                status=TaskStatus.COMPLETED,
                event_id=sample_event.id
            ),
            Task(
                title="Clean office",
                description="description for task",
                status=TaskStatus.PENDING,
                event_id=sample_event.id
            ),
            Task(
                title="Clean dinning",
                description="description for task",
                status=TaskStatus.IN_PROGRESS,
                event_id=admin_event.id
            ),
        ]

        for task in tasks:
            db_session.add(task)
        await db_session.commit()

        for task in tasks:
            await db_session.refresh(task)

        return tasks

    # CREATE EVENT TESTS
    @pytest.mark.asyncio
    async def test_create_task_success(
            self,
            async_client: AsyncClient,
            db_session: AsyncSession,
            sample_user: User,
            mock_get_current_user,
            sample_event: Event,
    ):
        """Test successful event task creation."""
        mock_get_current_user.return_value = sample_user

        task_data = {
            "title": "cleaning New Conference center",
            "description": "A great conference",
            "status": "pending"
        }
        url = f"{TASK_URL}{sample_event.id}/tasks"
        response = await async_client.post(url, json=task_data)

        assert response.status_code == 201
        data = response.json()

        assert data["title"] == task_data["title"]
        assert data["description"] == task_data["description"]
        assert data["status"] == task_data["status"]
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

        # Verify event task was created in database
        stmt = select(Task).where(Task.id == data["id"])
        result = await db_session.execute(stmt)
        db_event = result.scalar_one_or_none()

        assert db_event is not None
        assert db_event.title == task_data["title"]
        assert db_event.event_id == sample_event.id

    @pytest.mark.asyncio
    async def test_create_task_missing_required_fields(
            self,
            async_client: AsyncClient,
            sample_user: User,
            mock_get_current_user,
            sample_event: Event,
    ):
        """Test event task creation with missing required fields."""
        mock_get_current_user.return_value = sample_user

        task_data = {
            "description": "A conference without title or date"
        }
        url = f"{TASK_URL}{sample_event.id}/tasks"
        response = await async_client.post(url, json=task_data)

        assert response.status_code == 400  # bad request

    @pytest.mark.asyncio
    async def test_list_events_tasks(
            self,
            async_client: AsyncClient,
            sample_user: User,
            sample_events: list[Event],
            mock_get_current_user,
            sample_event: Event,
    ):
        mock_get_current_user.return_value = sample_user
        url = f"{TASK_URL}{sample_event.id}/tasks"
        response = await async_client.get(url)

        assert response.status_code == 200
        data = response.json()

        assert len(data) == 3


    @pytest.mark.asyncio
    async def test_admin_sess_only_tasks_for_his_event(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user,
            admin_event: Event,
    ):
        """Test that admin users see all events."""
        mock_get_current_user.return_value = admin_user
        url = f"{TASK_URL}{admin_event.id}/tasks"
        response = await async_client.get(url)

        assert response.status_code == 200
        data = response.json()

        # Admin should see his tasks (1 task total)
        assert len(data) == 1
