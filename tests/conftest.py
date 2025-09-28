# conftest.py
from datetime import datetime, timedelta
from asgi_lifespan import LifespanManager

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock
from httpx import AsyncClient
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.sql.functions import current_user

from app.main import app  # Your FastAPI app
from app.core.database import DBBase as Base
from app.common.dependencies import get_current_user, get_db
from app.models import User, Event, EventStatus

# Test database setup
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine):
    """Create test database session."""
    TestSessionLocal = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
def mock_get_current_user():
    """Create a mock for get_current_user dependency."""
    return AsyncMock()


@pytest_asyncio.fixture
async def async_client(db_session: AsyncSession, mock_get_current_user):
    """Create async test client with dependency overrides."""

    # Override database dependency
    async def override_get_db():
        yield db_session

    # Override auth dependency
    async def override_get_current_user():
        return mock_get_current_user.return_value

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    async with LifespanManager(app):
        async with AsyncClient(app=app, base_url="http://testserver") as client:
            yield client

    # Clean up overrides
    app.dependency_overrides.clear()


# Alternative sync client fixture if needed
@pytest.fixture
def sync_client(db_session: AsyncSession, mock_get_current_user):
    """Create sync test client with dependency overrides."""

    async def override_get_db():
        yield db_session

    async def override_get_current_user():
        return mock_get_current_user.return_value

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


# Utility fixtures for common test data
@pytest_asyncio.fixture
async def sample_user(db_session: AsyncSession):
    """Create a sample regular user."""
    user = User(
        id=1,
        email="test@example.com",
        username="test@example.com",
        full_name="Test User",
        role="user"
    )
    user.set_password("testpass123")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession):
    """Create an admin user."""
    user = User(
        id=2,
        email="admin@example.com",
        username="admin",
        role="admin",
        full_name="Admin User"
    )
    user.set_password("testpass123")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest_asyncio.fixture
async def sample_event(db_session: AsyncSession, sample_user: User):
    """Create a sample user event."""
    event = Event(
        title="Python Conference",
        description="Annual Python conference",
        date=datetime.now() + timedelta(days=30),
        location="San Francisco",
        status=EventStatus.UPCOMING,
        owner_id=sample_user.id
    )

    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)
    return event


@pytest_asyncio.fixture
async def admin_event(db_session: AsyncSession, admin_user: User):
    """Create a sample admin user event."""
    event = Event(
        title="Python Conference",
        description="Annual Python conference",
        date=datetime.now() + timedelta(days=30),
        location="San Francisco",
        status=EventStatus.UPCOMING,
        owner_id=admin_user.id
    )

    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)
    return event