from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.schemas.user_schemas import UserRecord


class UserRepository:
    UPDATABLE_COLUMNS = {'first_name', 'last_name', 'birth_date'}

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: UUID) -> UserRecord | None:
        query = text(
            """
            SELECT * from users
            WHERE id = :user_id;
            """
        )

        result = await self.session.execute(query, {'user_id': user_id})

        row = result.mappings().one_or_none()

        return UserRecord.model_validate(row) if row else None

    async def get_by_google_id(self, google_id: str) -> UserRecord | None:

        query = text(
            """
            SELECT * from users
            WHERE google_id = :google_id;
            """
        )

        result = await self.session.execute(query, {'google_id': google_id})

        row = result.mappings().one_or_none()

        return UserRecord.model_validate(row) if row else None

    async def add(
        self, google_id: str, email: str, first_name: str, last_name: str
    ) -> UserRecord:

        query = text(
            """
            INSERT INTO users (
            google_id,
            first_name,
            last_name,
            email
            )
            VALUES (
            :google_id,
            :first_name,
            :last_name,
            :email
            )
            RETURNING *;
            """
        )

        result = await self.session.execute(
            query,
            {
                'google_id': google_id,
                'email': email,
                'first_name': first_name,
                'last_name': last_name,
            },
        )

        row = result.mappings().one()

        return UserRecord.model_validate(row)

    async def delete(self, user_id: UUID) -> None:

        query = text(
            """
            DELETE FROM users
            WHERE id = :user_id;
            """
        )

        await self.session.execute(query, {'user_id': user_id})

    async def update(self, user_id: UUID, changes: dict) -> UserRecord | None:
        columns = [c for c in changes if c in self.UPDATABLE_COLUMNS]
        if not columns:
            return await self.get_by_id(user_id)

        set_clause = ', '.join(f'{c} = :{c}' for c in columns)

        query = text(
            f"""
            UPDATE users SET {set_clause}
            WHERE id = :user_id
            RETURNING *;
            """
        )

        params = {c: changes[c] for c in columns} | {'user_id': user_id}

        result = await self.session.execute(query, params)

        row = result.mappings().one_or_none()

        return UserRecord.model_validate(row) if row else None
