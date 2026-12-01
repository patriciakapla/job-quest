from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.schemas.resume_schemas import ResumeRecord


class ResumeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(
        self, user_id: UUID, resume_id: UUID
    ) -> ResumeRecord | None:
        query = text(
            """
            SELECT * FROM resume
            WHERE id = :resume_id
                AND user_id = :user_id;
            """
        )

        result = await self.session.execute(
            query, {'user_id': user_id, 'resume_id': resume_id}
        )

        row = result.mappings().one_or_none()

        return ResumeRecord.model_validate(row) if row else None

    async def get_user_resumes(self, user_id: UUID) -> list[ResumeRecord]:

        query = text("""
            SELECT * FROM resume
            WHERE user_id = :user_id;
            """)
        response = await self.session.execute(query, {'user_id': user_id})

        rows = response.mappings().all()

        return [ResumeRecord.model_validate(row) for row in rows]

    async def add(
        self, data: dict, user_id: UUID, object_key: str, size_bytes: int
    ) -> ResumeRecord:

        query = text(
            """
            INSERT INTO resume (
            user_id,
            "name",
            object_key,
            size_bytes
            )
            VALUES (
            :user_id,
            :name,
            :object_key,
            :size_bytes
            )
            RETURNING *;
            """
        )

        params = {
            **data,
            'user_id': user_id,
            'object_key': object_key,
            'size_bytes': size_bytes,
        }

        response = await self.session.execute(query, params)
        row = response.mappings().one()

        return ResumeRecord.model_validate(row)

    async def delete(self, user_id: UUID, resume_id: UUID) -> None:

        query = text(
            """
            DELETE FROM resume
            WHERE id = :resume_id
                AND user_id = :user_id;
            """
        )
        await self.session.execute(
            query, {'resume_id': resume_id, 'user_id': user_id}
        )

    async def check_storage_usage(self, user_id: UUID) -> int:
        query = text(
            """
            SELECT COALESCE(SUM(size_bytes), 0)
            FROM resume WHERE user_id = :user_id;
            """
        )

        response = await self.session.execute(query, {'user_id': user_id})

        return response.scalar_one()
