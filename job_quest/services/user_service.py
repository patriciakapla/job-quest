from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.exceptions import UserNotFoundError
from job_quest.repositories.user_repository import UserRepository
from job_quest.schemas.user_schemas import UserRecord, UserUpdate


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user = UserRepository(session)

    async def update(self, user_id: UUID, data: UserUpdate) -> UserRecord:
        changes = data.model_dump(exclude_unset=True)
        user = await self.user.update(user_id, changes)
        if user is None:
            raise UserNotFoundError()
        await self.session.commit()
        return user

    async def delete(self, user_id: UUID) -> None:
        await self.user.delete(user_id)
        await self.session.commit()
