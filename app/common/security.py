# from argon2 import PasswordHasher
# from argon2.exceptions import VerifyMismatchError
# from sqlalchemy import Column
#
# # Globals
# ph = PasswordHasher()
#
#
# async def hash_password(*, raw: str):
#     """
#     Hash password
#     """
#     return ph.hash(raw)
#
#
# async def verify_password(*, raw: str, hashed: str | Column[str]):
#     """
#     Verify password
#     """
#     try:
#         return ph.verify(hash=str(hashed), password=raw)
#     except VerifyMismatchError:
#         return False
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.core.settings import get_settings

settings = get_settings()

# Password hashing context
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash.,
    i am using >72 as bcrypt raise error when you hash a password longer than 72 bytes
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generate password hash with proper handling of long passwords."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_token(token: str) -> dict:
    """Verify and decode JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        expiry_timestamp = payload.get("exp")  # expiry: 1758964576 (Unix timestamp)
        current_timestamp = datetime.now(timezone.utc).timestamp()
        if expiry_timestamp < current_timestamp:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

def _create_refresh_token(user_id: int) -> str:
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    expire = datetime.utcnow() + expires_delta

    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "type": "refresh"
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_refresh_token(db_session, user_id):
    from app.models.user import RefreshToken

    """Create a new refresh token and revoke all existing ones."""
    # Revoke existing refresh tokens
    db_session.query(RefreshToken).filter(
        RefreshToken.user_id == user_id,
        RefreshToken.is_active == True
    ).update({"is_active": False})

    # Create new refresh token
    refresh_str = _create_refresh_token(user_id)
    refresh_token = RefreshToken(user_id=user_id, token=refresh_str)
    db_session.add(refresh_token)
    db_session.commit()
    return refresh_token.token

def revoke_refresh_token(db_session, refresh_token) -> bool:
    from app.models.user import RefreshToken
    """Revoke a specific refresh token."""
    db_refresh_token = db_session.query(RefreshToken).filter(
        RefreshToken.token == refresh_token
    ).first()

    if db_refresh_token:
        db_refresh_token.revoke()
        db_session.commit()
        return True
    return False


def revoke_refresh_tokens(db_session, user_id) -> bool:
    from app.models.user import RefreshToken, User
    """Revoke all tokens for a user (useful for logout from all devices)."""
    user = db_session.query(User).filter(User.id == user_id).first()
    if user:
        # Revoke all refresh tokens
        db_session.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.is_active == True
        ).update({"is_active": False})

        db_session.commit()
        return True
    return False