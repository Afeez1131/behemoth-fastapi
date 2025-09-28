from typing import List

import pytest
import pytest_asyncio
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from unittest.mock import AsyncMock

from app.models import Event, User, EventStatus
from app.schemas.event import EventCreate

from app.core.settings import get_settings

settings = get_settings()
BASE_URL = settings.BASE_URL

EVENT_URL = f"{BASE_URL}/api/events/"

class TestEventRoutes:
    """Test suite for event routes."""

    @pytest_asyncio.fixture
    async def sample_events(self, db_session: AsyncSession, sample_user: User, admin_user: User):
        """Create sample events for testing."""
        events = [
            Event(
                title="Python Conference",
                description="Annual Python conference",
                date=datetime.now() + timedelta(days=30),
                location="San Francisco",
                status=EventStatus.UPCOMING,
                owner_id=sample_user.id
            ),
            Event(
                title="Tech Meetup",
                description="Monthly tech meetup",
                date=datetime.now() - timedelta(days=10),
                location="New York",
                status=EventStatus.COMPLETED,
                owner_id=sample_user.id
            ),
            Event(
                title="Admin Event",
                description="Admin-only event",
                date=datetime.now() + timedelta(days=15),
                location="Remote",
                status=EventStatus.UPCOMING,
                owner_id=admin_user.id
            ),
            Event(
                title="Cancelled Workshop",
                description="Workshop that was cancelled",
                date=datetime.now() + timedelta(days=5),
                location="Boston",
                status=EventStatus.CANCELLED,
                owner_id=sample_user.id
            ),
        ]

        for event in events:
            db_session.add(event)
        await db_session.commit()

        for event in events:
            await db_session.refresh(event)

        return events

    # CREATE EVENT TESTS
    @pytest.mark.asyncio
    async def test_create_event_success(
            self,
            async_client: AsyncClient,
            db_session: AsyncSession,
            sample_user: User,
            mock_get_current_user
    ):
        """Test successful event creation."""
        mock_get_current_user.return_value = sample_user

        event_data = {
            "title": "New Conference",
            "description": "A great conference",
            "date": (datetime.now() + timedelta(days=60)).isoformat(),
            "location": "Seattle",
            "status": "upcoming"
        }
        response = await async_client.post(EVENT_URL, json=event_data)

        assert response.status_code == 201
        data = response.json()

        assert data["title"] == event_data["title"]
        assert data["description"] == event_data["description"]
        assert data["location"] == event_data["location"]
        assert data["status"] == event_data["status"]
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

        # Verify event was created in database
        stmt = select(Event).where(Event.id == data["id"])
        result = await db_session.execute(stmt)
        db_event = result.scalar_one_or_none()

        assert db_event is not None
        assert db_event.title == event_data["title"]
        assert db_event.owner_id == sample_user.id

    @pytest.mark.asyncio
    async def test_create_event_missing_required_fields(
            self,
            async_client: AsyncClient,
            sample_user: User,
            mock_get_current_user
    ):
        """Test event creation with missing required fields."""
        mock_get_current_user.return_value = sample_user

        event_data = {
            "description": "A conference without title or date"
        }

        response = await async_client.post(EVENT_URL, json=event_data)

        assert response.status_code == 400  # Bad request

    @pytest.mark.asyncio
    async def test_list_events_default_pagination(
            self,
            async_client: AsyncClient,
            sample_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        mock_get_current_user.return_value = sample_user

        response = await async_client.get(EVENT_URL)

        assert response.status_code == 200
        data = response.json()

        assert "events" in data
        assert "total" in data
        assert "skip" in data
        assert "limit" in data
        assert data["skip"] == 0
        assert data["limit"] == 10

        # User should only see their own events (3 events)
        assert data["total"] == 3
        assert len(data["events"]) == 3

        # Events should be ordered by date desc
        events = data["events"]
        dates = [datetime.fromisoformat(event["date"].replace('Z', '+00:00')) for event in events]
        assert dates == sorted(dates, reverse=True)

    @pytest.mark.asyncio
    async def test_list_events_admin_sees_all(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        """Test that admin users see all events."""
        mock_get_current_user.return_value = admin_user

        response = await async_client.get(EVENT_URL)

        assert response.status_code == 200
        data = response.json()

        # Admin should see all events (4 events total)
        assert data["total"] == 4
        assert len(data["events"]) == 4

    @pytest.mark.asyncio
    async def test_list_events_with_pagination(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        """Test listing events with custom pagination."""
        mock_get_current_user.return_value = admin_user

        response = await async_client.get(f"{EVENT_URL}?skip=1&limit=2")

        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 4
        assert data["skip"] == 1
        assert data["limit"] == 2
        assert len(data["events"]) == 2

    @pytest.mark.asyncio
    async def test_list_events_search_by_title(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        """Test searching events by title."""
        mock_get_current_user.return_value = admin_user

        response = await async_client.get(f"{EVENT_URL}?search=conference")

        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 1
        assert len(data["events"]) == 1
        assert "conference" in data["events"][0]["title"].lower()

    @pytest.mark.asyncio
    async def test_list_events_filter_by_status(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        """Test filtering events by status."""
        mock_get_current_user.return_value = admin_user

        response = await async_client.get(f"{EVENT_URL}?status=upcoming")

        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 2
        assert len(data["events"]) == 2
        for event in data["events"]:
            assert event["status"] == "upcoming"

    @pytest.mark.asyncio
    async def test_list_events_filter_by_date_range(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        """Test filtering events by date range."""
        mock_get_current_user.return_value = admin_user

        start_date = (datetime.now() + timedelta(days=1)).isoformat()

        response = await async_client.get(f"{EVENT_URL}?start_date={start_date}")

        assert response.status_code == 200
        data = response.json()

        # Should only return future events
        assert data["total"] >= 1
        for event in data["events"]:
            event_date = datetime.fromisoformat(event["date"].replace('Z', '+00:00'))
            assert event_date >= datetime.fromisoformat(start_date.replace('Z', '+00:00'))

    @pytest.mark.asyncio
    async def test_list_events_combined_filters(
            self,
            async_client: AsyncClient,
            admin_user: User,
            sample_events: list[Event],
            mock_get_current_user
    ):
        """Test combining multiple filters."""
        mock_get_current_user.return_value = admin_user

        response = await async_client.get(f"{EVENT_URL}?status=upcoming&search=event")

        assert response.status_code == 200
        data = response.json()

        for event in data["events"]:
            assert event["status"] == "upcoming"
            assert "event" in event["title"].lower() or "event" in event["description"].lower()

    @pytest.mark.asyncio
    async def test_list_events_invalid_pagination_params(
            self,
            async_client: AsyncClient,
            sample_user: User,
            mock_get_current_user
    ):
        """Test list events with invalid pagination parameters."""
        mock_get_current_user.return_value = sample_user

        # Test negative skip
        response = await async_client.get(f"{EVENT_URL}?skip=-1")
        assert response.status_code == 400

        # Test limit too high
        response = await async_client.get(f"{EVENT_URL}?limit=200")
        assert response.status_code == 400

        # Test limit too low
        response = await async_client.get(f"{EVENT_URL}?limit=0")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_list_events_empty_results(
            self,
            async_client: AsyncClient,
            sample_user: User,
            mock_get_current_user
    ):
        """Test listing events when no events match criteria."""
        mock_get_current_user.return_value = sample_user

        response = await async_client.get(f"{EVENT_URL}?search=nonexistent")

        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 0
        assert len(data["events"]) == 0
        assert data["skip"] == 0
        assert data["limit"] == 10

    @pytest.mark.asyncio
    async def test_get_an_event(
            self,
            async_client: AsyncClient,
            sample_user: User,
            sample_event: Event,
            sample_events: List[Event],
            mock_get_current_user
    ):
        """Test getting an event."""
        mock_get_current_user.return_value = sample_user
        url = f"{EVENT_URL}{sample_event.id}"
        response = await async_client.get(url)

        assert response.status_code == 200
        data = response.json()
        assert "title" in data
        assert "description" in data
        assert data["owner"]["email"] == sample_user.email
        assert data["owner"]["full_name"] == sample_user.full_name

    @pytest.mark.asyncio
    async def test_get_another_user_event_fails(
            self,
            async_client: AsyncClient,
            sample_user: User,
            admin_event: Event,
            sample_events: List[Event],
            mock_get_current_user
    ):
        """Test getting an event."""
        mock_get_current_user.return_value = sample_user
        url = f"{EVENT_URL}{admin_event.id}"
        response = await async_client.get(url)
        assert response.status_code == 403
        data = response.json()
        assert "detail" in data
        assert data["detail"] == "Not authorized to view this event"
