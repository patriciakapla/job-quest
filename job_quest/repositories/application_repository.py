from uuid import UUID

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession


class ApplicationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(
        self, user_id: UUID, application_id: UUID
    ) -> RowMapping | None:
        query = text("""
            SELECT *
            FROM application a
            WHERE a.id = :application_id
                AND a.user_id = :user_id;
        """)
        result = await self.session.execute(
            query, {'application_id': application_id, 'user_id': user_id}
        )
        return result.mappings().one_or_none()

    async def get_user_applications(self, user_id: UUID) -> list[RowMapping]:

        query = text("""
            SELECT *
            FROM application a
            WHERE a.user_id = :user_id
            ORDER BY a.created_at DESC, updated_at DESC;
        """)

        result = await self.session.execute(query, {'user_id': user_id})

        application_list = list(result.mappings().all())

        return application_list

    async def add(self, user_id: UUID, data: dict) -> RowMapping:

        query = text(
            """
            INSERT INTO application (
            user_id,
            title,
            resume_id,
            company,
            "location",
            "description",
            notes,
            technologies,
            currency_code,
            salary_period,
            offered_salary_min,
            offered_salary_max,
            expected_salary_min,
            expected_salary_max,
            job_posting_url,
            source_platform,
            "status",
            custom_status
            )
            VALUES (
            :user_id,
            :title,
            :resume_id,
            :company,
            :"location",
            :"description",
            :notes,
            :technologies,
            :currency_code,
            :salary_period,
            :offered_salary_min,
            :offered_salary_max,
            :expected_salary_min,
            :expected_salary_max,
            :job_posting_url,
            :source_platform,
            :"status",
            :custom_status
            )
            RETURNING *;
            """
        )
        params = {**data, 'user_id': user_id}

        result = await self.session.execute(query, params)

        return result.mappings().one()

    async def delete(self, user_id: UUID, data: dict) -> None:

        query = text(
            """
            DELETE FROM application
            WHERE id = :application_id
                AND user_id = :user_id;
            """
        )

        params = {**data, 'user_id': user_id}

        await self.session.execute(query, params)
