from fastapi import APIRouter, Request, status

from job_quest.core.database import DB_Session
from job_quest.core.security import CurrentUser
from job_quest.schemas.user_schemas import UserPublic, UserUpdate
from job_quest.services.user_service import UserService

router = APIRouter(prefix='/user', tags=['user'])


@router.patch('/me', status_code=status.HTTP_200_OK, response_model=UserPublic)
async def update_user(
    data: UserUpdate, session: DB_Session, current_user: CurrentUser
):
    service = UserService(session)

    return await service.update(current_user.id, data)


@router.delete('/me', status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    request: Request, session: DB_Session, current_user: CurrentUser
):
    service = UserService(session)

    await service.delete(current_user.id)

    request.session.clear()
