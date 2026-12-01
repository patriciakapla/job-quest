from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.exceptions import (
    InvalidFileSizeError,
    ResumeNotFoundError,
    UserLimitExceeded,
)
from job_quest.repositories.resume_repository import ResumeRepository
from job_quest.schemas.resume_schemas import ResumeCreate, ResumeRecord

USER_STORAGE_LIMIT_BYTES = 10 * 1024 * 1024
FILE_LIMIT_BYTES = 2 * 1024 * 1024


class ResumeService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.resume = ResumeRepository(session)

    async def create(
        self, data: ResumeCreate, user_id: UUID, file: UploadFile
    ) -> ResumeRecord:

        object_key = f'resumes/{user_id}/{uuid4()}'

        if not file.size or file.size > FILE_LIMIT_BYTES:
            raise InvalidFileSizeError()

        storage_usage = await self.resume.check_storage_usage(user_id)

        if storage_usage + file.size > USER_STORAGE_LIMIT_BYTES:
            raise UserLimitExceeded()

        resume = await self.resume.add(
            data.model_dump(), user_id, object_key, file.size
        )

        """
        TODO:

        adicionar contador storage_used_bytes no usuário
        antes do upload fazer reserva atômica
        ao apagar resume subtrair tamanho do contador.
        se upload falhar, desfazer reserva

        adicionar tabela de storage total
        se upload chegar no limite, impedir upload

        upload to cloudflare R2 - boto3 already added to uv

        if upload succeeds, commit the insert
        """
        await self.session.commit()

        return resume

    async def get_by_id(self, user_id: UUID, resume_id: UUID) -> ResumeRecord:

        resume = await self.resume.get_by_id(user_id, resume_id)

        if resume is None:
            raise ResumeNotFoundError()

        return resume

    async def get_resume_list(self, user_id: UUID) -> list[ResumeRecord]:

        resume_list = await self.resume.get_user_resumes(user_id)

        return resume_list

    async def delete_resume(self, user_id: UUID, resume_id: UUID) -> None:
        resume = await self.resume.get_by_id(user_id, resume_id)

        if resume is None:
            raise ResumeNotFoundError()

        await self.resume.delete(user_id, resume_id)
        await self.session.commit()
