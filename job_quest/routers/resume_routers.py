from uuid import UUID, uuid4

from fastapi import APIRouter, status

from job_quest.core.database import DB_Session
from job_quest.core.security import CurrentUser
from job_quest.schemas.resume_schemas import ResumeCreate, ResumePublic
from job_quest.services.resume_service import ResumeService

router = APIRouter(prefix='/resumes', tags=['resumes'])


@router.post(
    '/', response_model=ResumePublic, status_code=status.HTTP_201_CREATED
)
async def create_resume(
    session: DB_Session, current_user: CurrentUser, data: ResumeCreate
):

    # TODO: IMPLEMENT FILE UPLOAD TO STORAGE (CLOUDFLARE R2)
    # already added boto3 to uv
    random_object_key = str(uuid4())
    size_bytes = 200

    service = ResumeService(session)

    return await service.create(
        data, current_user.id, random_object_key, size_bytes
    )


@router.get(
    '/{resume_id}', response_model=ResumePublic, status_code=status.HTTP_200_OK
)
async def get_resume_by_id(
    session: DB_Session, current_user: CurrentUser, resume_id: UUID
):
    service = ResumeService(session)

    return await service.get_by_id(current_user.id, resume_id)


@router.get(
    '/', response_model=list[ResumePublic], status_code=status.HTTP_200_OK
)
async def get_resume_list(session: DB_Session, current_user: CurrentUser):
    service = ResumeService(session)

    return await service.get_resume_list(current_user.id)


@router.delete('/{resume_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    session: DB_Session, current_user: CurrentUser, resume_id: UUID
):
    service = ResumeService(session)

    await service.delete_resume(current_user.id, resume_id)
