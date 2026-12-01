from uuid import uuid4

import pytest
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.repositories.resume_repository import ResumeRepository
from job_quest.repositories.user_repository import UserRepository
from job_quest.schemas.resume_schemas import ResumePublic
from job_quest.services.resume_service import (
    FILE_LIMIT_BYTES,
    USER_STORAGE_LIMIT_BYTES,
)
from tests.factories.resume_factory import ResumeFactory
from tests.factories.user_factory import UserFactory

FILE_SIZE = 300
NAME = 'My CV'


def pdf(size_bytes: int) -> dict:
    return {'file': ('cv.pdf', b'x' * size_bytes, 'application/pdf')}


async def fill_storage(session: AsyncSession, user_id, total_bytes: int):
    """Insert resumes for user_id adding up to total_bytes."""
    repo = ResumeRepository(session)
    while total_bytes > 0:
        size = min(total_bytes, FILE_LIMIT_BYTES)
        await repo.add({'name': None}, user_id, str(uuid4()), size)
        total_bytes -= size
    await session.commit()


@pytest.mark.asyncio
async def test_create_resume(authenticated_client, session, user):
    response = authenticated_client.post(
        '/resumes/', data={'name': NAME}, files=pdf(FILE_SIZE)
    )

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body['name'] == NAME
    assert body['size_bytes'] == FILE_SIZE

    await session.rollback()  # fails below if the service didn't commit
    stored = await ResumeRepository(session).get_by_id(user.id, body['id'])

    assert stored is not None
    assert stored.name == NAME
    assert stored.size_bytes == FILE_SIZE
    assert stored.object_key.startswith(f'resumes/{user.id}/')


@pytest.mark.asyncio
async def test_create_resume_without_name(authenticated_client, session, user):
    response = authenticated_client.post('/resumes/', files=pdf(300))

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()['name'] is None


def test_create_resume_with_blank_name_stores_null(authenticated_client):
    response = authenticated_client.post(
        '/resumes/', data={'name': '   '}, files=pdf(300)
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()['name'] is None


def test_create_resume_without_file(authenticated_client):
    response = authenticated_client.post('/resumes/', data={'name': 'cv'})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_create_resume_with_empty_file(authenticated_client):
    response = authenticated_client.post('/resumes/', files=pdf(0))

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_create_resume_at_file_limit(authenticated_client):
    response = authenticated_client.post(
        '/resumes/', files=pdf(FILE_LIMIT_BYTES)
    )

    assert response.status_code == status.HTTP_201_CREATED


def test_create_resume_over_file_limit(authenticated_client):
    response = authenticated_client.post(
        '/resumes/', files=pdf(FILE_LIMIT_BYTES + 1)
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_create_resume_up_to_storage_limit(
    authenticated_client, session, user
):
    await fill_storage(
        session, user.id, USER_STORAGE_LIMIT_BYTES - FILE_LIMIT_BYTES
    )

    response = authenticated_client.post(
        '/resumes/', files=pdf(FILE_LIMIT_BYTES)
    )

    assert response.status_code == status.HTTP_201_CREATED


@pytest.mark.asyncio
async def test_create_resume_over_storage_limit(
    authenticated_client, session, user
):
    await fill_storage(session, user.id, USER_STORAGE_LIMIT_BYTES - 100)

    response = authenticated_client.post('/resumes/', files=pdf(101))

    assert response.status_code == status.HTTP_413_CONTENT_TOO_LARGE

    await session.rollback()
    usage = await ResumeRepository(session).check_storage_usage(user.id)
    assert usage == USER_STORAGE_LIMIT_BYTES - 100


def test_create_resume_unauthenticated(client):
    response = client.post('/resumes/', files=pdf(300))

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_resume_by_id(authenticated_client, resume):
    response = authenticated_client.get(f'/resumes/{resume.id}')

    assert response.status_code == status.HTTP_200_OK
    assert ResumePublic.model_validate(response.json()) == ResumePublic(
        **resume.model_dump()
    )


def test_get_resume_by_id_not_found(authenticated_client):
    response = authenticated_client.get(f'/resumes/{uuid4()}')

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio
async def test_get_resume_by_id_of_other_user(authenticated_client, session):
    fake_user = UserFactory()
    other_user = await UserRepository(session).add(
        google_id=fake_user.google_id,
        email=fake_user.email,
        first_name=fake_user.first_name,
        last_name=fake_user.last_name,
    )
    fake = ResumeFactory()
    other_resume = await ResumeRepository(session).add(
        {'name': fake.name}, other_user.id, fake.object_key, fake.size_bytes
    )
    await session.commit()

    response = authenticated_client.get(f'/resumes/{other_resume.id}')

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_resume_list(authenticated_client, resume):
    response = authenticated_client.get('/resumes/')

    assert response.status_code == status.HTTP_200_OK
    assert [r['id'] for r in response.json()] == [str(resume.id)]


def test_get_resume_list_empty(authenticated_client):
    response = authenticated_client.get('/resumes/')

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


@pytest.mark.asyncio
async def test_delete_resume(authenticated_client, session, resume):
    response = authenticated_client.delete(f'/resumes/{resume.id}')

    assert response.status_code == status.HTTP_204_NO_CONTENT

    await session.rollback()  # fails below if the service didn't commit
    stored = await ResumeRepository(session).get_by_id(
        resume.user_id, resume.id
    )
    assert stored is None


def test_delete_resume_not_found(authenticated_client):
    response = authenticated_client.delete(f'/resumes/{uuid4()}')

    assert response.status_code == status.HTTP_404_NOT_FOUND
