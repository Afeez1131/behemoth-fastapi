from typing import List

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

LOGIN_URL = f"{BASE_URL}/api/auth/login"
SIGNUP_URL = f"{BASE_URL}/api/auth/signup"



class TestLoginRoute:
    @pytest_asyncio.fixture
    async def sample_users(self, db_session: AsyncSession):
        users = [
            User(
                username="user@mail.com",
                email="user@mail.com",
                full_name="User Mail",
                role="user"
            ),
            User(
                username="user2@mail.com",
                email="user2@mail.com",
                full_name="User2 Mail",
                role="user"
            )
        ]

        for user in users:
            user.set_password("testpass123")
            db_session.add(user)

        await db_session.commit()
        for user in users:
           await db_session.refresh(user)

        return users

    @pytest.mark.asyncio
    async def test_signup_success(
            self,
            async_client: AsyncClient,
            db_session: AsyncSession,
    ):
        user_data = {
            "username": "user11",
            "full_name": "User11 Doe",
            "email": "user11@mail.com",
            "role": "user",
            "password": "testpass123"
        }
        print(f'login url: {LOGIN_URL}')
        print(f'signup url: {SIGNUP_URL}')

        response = await async_client.post(SIGNUP_URL, json=user_data)
        assert response.status_code == 200
        data = response.json()
        assert "full_name" in data
        assert "email" in data
        assert "is_active" in data


    @pytest.mark.asyncio
    async def test_signup_failure(
            self,
            async_client: AsyncClient,
            db_session: AsyncSession,
    ):
        user_data = {
            "username": "user11",
            "full_name": "User11 Doe",
            "role": "user",
            "password": "testpass123"
        }
        response = await async_client.post(SIGNUP_URL, json=user_data)
        assert response.status_code == 400 # Bad request

    @pytest.mark.asyncio
    async def test_signup_fail_without_password(
            self,
            async_client: AsyncClient,
            db_session: AsyncSession,
    ):
        user_data = {
            "username": "user11",
            "email": "user11@mail.com",
            "full_name": "User11 Doe",
            "role": "user",
        }
        response = await async_client.post(SIGNUP_URL, json=user_data)
        assert response.status_code == 400  # Bad request

    @pytest.mark.asyncio
    async def test_login_success(
            self,
            async_client: AsyncClient,
            sample_users: List[User],
            db_session: AsyncSession,
    ):

        user_data = {
            "username": "user@mail.com",
            "password": "testpass123",
        }
        response = await async_client.post(LOGIN_URL, json=user_data)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert "expires_in" in data
        assert "full_name" in data["user"]

    @pytest.mark.asyncio
    async def test_login_fail_without_correct_data(
            self,
            async_client: AsyncClient,
            sample_users: List[User],
            db_session: AsyncSession,
    ):

        user_data = {
            "username": "user33@mail.com",
            "password": "testpass123",
        }
        response = await async_client.post(LOGIN_URL, json=user_data)
        assert response.status_code == 401
        data = response.json()
        assert "access_token" not in data
        assert "token_type" not in data
        assert "expires_in" not in data

