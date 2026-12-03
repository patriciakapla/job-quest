from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.exceptions import (
    ApplicationNotFoundError,
    InvalidSalaryRangeError,
    ResumeNotFoundError,
)
from job_quest.repositories.application_repository import ApplicationRepository
from job_quest.repositories.resume_repository import ResumeRepository
from job_quest.schemas.application_schemas import (
    ApplicationCreate,
    ApplicationRecord,
    ApplicationUpdate,
)


class ApplicationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.application = ApplicationRepository(session)
        self.resume = ResumeRepository(session)

    async def create(self, data: ApplicationCreate, user_id: UUID):

        await self._validate_resume(user_id, data.resume_id)

        self._validate_salary_range(
            'expected', data.expected_salary_min, data.expected_salary_max
        )
        self._validate_salary_range(
            'offered', data.offered_salary_min, data.offered_salary_max
        )

        application = await self.application.add(user_id, data.model_dump())

        await self.session.commit()

        return application

    async def update(
        self,
        data: ApplicationUpdate,
        user_id: UUID,
        application_id: UUID,
    ) -> ApplicationRecord:

        await self._validate_resume(user_id, data.resume_id)

        current = await self.get_application_by_id(user_id, application_id)
        changes = data.model_dump(exclude_unset=True)
        merged = current.model_copy(update=changes)

        self._validate_salary_range(
            'expected', merged.expected_salary_min, merged.expected_salary_max
        )
        self._validate_salary_range(
            'offered', merged.offered_salary_min, merged.offered_salary_max
        )

        application = await self.application.update(
            user_id, application_id, changes
        )

        if application is None:
            raise ApplicationNotFoundError()

        await self.session.commit()

        return application

    async def get_application_by_id(
        self, user_id: UUID, application_id: UUID
    ) -> ApplicationRecord:
        application = await self.application.get_by_id(user_id, application_id)

        if application is None:
            raise ApplicationNotFoundError()

        return application

    async def get_application_list(self, user_id: UUID):

        application_list = await self.application.get_user_applications(
            user_id
        )
        return application_list

    async def delete_application(self, user_id: UUID, application_id: UUID):
        application = await self.application.get_by_id(user_id, application_id)

        if application is None:
            raise ApplicationNotFoundError()

        await self.application.delete(user_id, application_id)
        await self.session.commit()

    @staticmethod
    def _validate_salary_range(
        salary_type: str, minimum: Decimal | None, maximum: Decimal | None
    ) -> None:
        if minimum is not None and maximum is not None and maximum < minimum:
            raise InvalidSalaryRangeError(salary_type)

    async def _validate_resume(
        self, user_id: UUID, resume_id: UUID | None
    ) -> None:

        if resume_id is None:
            return

        resume = await self.resume.get_by_id(
            user_id=user_id,
            resume_id=resume_id,
        )

        if resume is None:
            raise ResumeNotFoundError()
