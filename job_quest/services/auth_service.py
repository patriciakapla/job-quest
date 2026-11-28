from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.repositories.user_repository import UserRepository
from job_quest.schemas.user_schemas import UserRecord


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user = UserRepository(session)

    async def get_or_create_google_user(
        self, google_id: str, email: str, first_name: str, last_name: str
    ) -> UserRecord:
        user = await self.user.get_by_google_id(google_id)

        if user is not None:
            return user

        user = await self.user.add(
            google_id=google_id,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )

        await self.session.commit()
        return user
