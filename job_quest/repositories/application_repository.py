from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.schemas.application_schemas import (
    ApplicationRecord,
)


class ApplicationRepository:
    UPDATABLE_COLUMNS = {
        'title',
        'resume_id',
        'company',
        'location',
        'description',
        'notes',
        'technologies',
        'currency_code',
        'salary_period',
        'offered_salary_min',
        'offered_salary_max',
        'expected_salary_min',
        'expected_salary_max',
        'job_posting_url',
        'source_platform',
        'applied_at',
        'status',
        'custom_status',
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(
        self, user_id: UUID, application_id: UUID
    ) -> ApplicationRecord | None:
        query = text("""
            SELECT *
            FROM application a
            WHERE a.id = :application_id
                AND a.user_id = :user_id;
        """)
        result = await self.session.execute(
            query, {'application_id': application_id, 'user_id': user_id}
        )

        row = result.mappings().one_or_none()

        return ApplicationRecord.model_validate(row) if row else None

    async def get_user_applications(
        self, user_id: UUID
    ) -> list[ApplicationRecord]:

        query = text("""
            SELECT *
            FROM application a
            WHERE a.user_id = :user_id
            ORDER BY a.created_at DESC, updated_at DESC;
        """)

        result = await self.session.execute(query, {'user_id': user_id})

        rows = result.mappings().all()

        return [ApplicationRecord.model_validate(row) for row in rows]

    async def add(self, user_id: UUID, data: dict) -> ApplicationRecord:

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
            custom_status,
            applied_at
            )
            VALUES (
            :user_id,
            :title,
            :resume_id,
            :company,
            :location,
            :description,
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
            :status,
            :custom_status,
            :applied_at
            )
            RETURNING *;
            """
        )
        params = {**data, 'user_id': user_id}

        result = await self.session.execute(query, params)

        row = result.mappings().one()

        return ApplicationRecord.model_validate(row)

    async def update(
        self, user_id: UUID, application_id: UUID, changes: dict
    ) -> ApplicationRecord | None:
        columns = [c for c in changes if c in self.UPDATABLE_COLUMNS]
        if not columns:
            return await self.get_by_id(user_id, application_id)

        set_clause = ', '.join(f'{c} = :{c}' for c in columns)
        query = text(
            f"""
            UPDATE application SET {set_clause}
            WHERE  id = :application_id
            AND user_id = :user_id
            RETURNING *
            """
        )

        params = {c: changes[c] for c in columns} | {
            'user_id': user_id,
            'application_id': application_id,
        }

        result = await self.session.execute(query, params)

        row = result.mappings().one_or_none()

        return ApplicationRecord.model_validate(row) if row else None

    async def delete(self, user_id: UUID, application_id: UUID) -> None:

        query = text(
            """
            DELETE FROM application
            WHERE id = :application_id
                AND user_id = :user_id;
            """
        )

        params = {'user_id': user_id, 'application_id': application_id}

        await self.session.execute(query, params)
