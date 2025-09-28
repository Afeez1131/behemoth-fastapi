import asyncio
from app.core.database import AsyncSessionLocal
from app.models.user import User, UserRole
from app.common.security import get_password_hash


async def create_admin_user():

    async with AsyncSessionLocal() as session:
        # Check if admin already exists
        from sqlalchemy import select
        print("=== Create Admin User ===")
        create_admin = input("Proceed to create an Admin User? [Y/n] ")
        if create_admin.lower() == "y":
            email = input("Email: ").strip()
            username = input("Username: ").strip()
            password = input("Password: ").strip()
            full_name = input("Full Name (optional): ").strip() or "Administrator"

            result = await session.execute(select(User).where(User.email == email))
            existing_admin = result.scalar_one_or_none()

            if existing_admin:
                print("Admin user already exists")
                return

            if not password:
                print("Password is required")
                return

            # Create admin user
            admin_user = User(
                email=email,
                username=username,
                full_name=full_name or "System Administrator",
                hashed_password=get_password_hash(password),
                role=UserRole.ADMIN,
                is_active=True
            )

            session.add(admin_user)
            await session.commit()
            print("Admin user created successfully")


if __name__ == "__main__":
    asyncio.run(create_admin_user())