
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str
    full_name: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(UserBase):
    full_name: str
    is_admin: bool
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserSignupResponse(UserResponse):
    message: Optional[str] = None

class TokenData(BaseModel):
    username: Optional[str] = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = Field(default="bearer")
    expires_in: int
    user: UserResponse