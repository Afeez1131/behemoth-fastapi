from datetime import timedelta,datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.common.dependencies import get_db
from app.common.security import verify_password, get_password_hash, create_access_token
from app.core.settings import get_settings
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserLogin, UserSignupResponse, LoginResponse
from app.common.dependencies import get_current_user

router = APIRouter()

settings = get_settings()


@router.post("/signup", response_model=UserSignupResponse)
async def signup(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """User registration."""
    # Check if user already exists using async queries
    result = await db.execute(select(User).filter(User.username == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    result = await db.execute(select(User).filter(User.username == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    # Create new user using the User's set_password method
    print(user_data)
    db_user = User(
        email=user_data.email,
        username=user_data.email,
        full_name=user_data.full_name,
    )
    db_user.set_password(user_data.password)  # Use the model method

    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)

    user_response = UserSignupResponse.model_validate(db_user)
    user_response.message = "User registered successfully"
    return user_response


@router.post("/login", response_model=LoginResponse)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).filter(User.username == credentials.username))
    user = result.scalar_one_or_none()

    if not user or not user.check_password(credentials.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )
    user_response = UserResponse.model_validate(user)
    response_data = LoginResponse(
        access_token=access_token,
        expires_in=int(access_token_expires.total_seconds()),
        user=user_response
    )
    return response_data


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information."""
    return current_user