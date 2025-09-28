import os
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv

from app.core.settings import get_settings

load_dotenv()

settings = get_settings()
DATABASE_URL = settings.DATABASE_URL # POSTGRES_DATABASE_URL

# For SQLite, use aiosqlite with async support
if DATABASE_URL.startswith("sqlite"):
    # Replace sqlite:// with sqlite+aiosqlite:// for async support
    if DATABASE_URL.startswith("sqlite://"):
        DATABASE_URL = DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://")

    # Create async engine for SQLite
    engine = create_async_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=True,  # Set to False in production
        poolclass=NullPool  # SQLite doesn't support connection pooling well
    )

else:
    # For PostgreSQL, use asyncpg
    if DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

    # Create async engine for PostgreSQL
    engine = create_async_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=100,  # The size of the connection pool
        max_overflow=10,  # The maximum number of connections that can be opened beyond the pool size. Set to -1 for no limit.
        echo=True,  # Set to False in production
    )


AsyncSessionLocal = sessionmaker(  # type: ignore
    bind=engine,  # type: ignore
    class_=AsyncSession,
    expire_on_commit=False,
)

DBBase = declarative_base()

