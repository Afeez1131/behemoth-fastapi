from datetime import datetime, timezone
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import DBBase as Base
from app.common.security import get_password_hash, verify_password
from enum import Enum as PyEnum

class TokenBase(Base):
    """Abstract base class for all token types."""
    __abstract__ = True

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(255), unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    @property
    def is_expired(self):
        """Check if the refresh token has expired."""
        return datetime.now(timezone.utc) > self.expires_at

    @property
    def is_valid(self):
        """Check if the refresh token is valid (active and not expired)."""
        return self.is_active and not self.is_expired

    def revoke(self):
        """Revoke this refresh token."""
        self.is_active = False
        self.revoked_at = datetime.now(timezone.utc)


class RefreshToken(TokenBase):
    __tablename__ = "refresh_tokens"

    # Relationships
    user = relationship("User", back_populates="refresh_tokens")


class UserRole(str, PyEnum):
    """User roles in the system."""
    USER = "user"          # Regular user
    ADMIN = "admin"        # Full administrative access

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    events = relationship("Event", back_populates="owner")
    refresh_tokens = relationship(
        "RefreshToken", back_populates="user",
        cascade="all, delete-orphan"
    )

    @property
    def is_admin(self):
        return self.role == UserRole.ADMIN

    def set_password(self, password):
        """Set the user's password (hashed)."""
        self.hashed_password = get_password_hash(password)

    def check_password(self, password):
        """Check if the provided password matches the stored hash."""
        return verify_password(password, self.hashed_password)

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"