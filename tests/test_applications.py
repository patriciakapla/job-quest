from dataclasses import asdict
from datetime import date, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.repositories.application_repository import ApplicationRepository
from job_quest.repositories.resume_repository import ResumeRepository
from job_quest.repositories.user_repository import UserRepository
from job_quest.schemas.application_schemas import (
    ApplicationCreate,
    ApplicationPublic,
    ApplicationRecord,
)
from job_quest.schemas.enums import SalaryPeriod, Status
from job_quest.schemas.resume_schemas import ResumeRecord
from tests.factories.application_factory import ApplicationFactory
from tests.factories.resume_factory import ResumeFactory
from tests.factories.user_factory import UserFactory


@pytest_asyncio.fixture
async def other_resume(session: AsyncSession) -> ResumeRecord:
    """A resume that belongs to another user."""
    fake_user = UserFactory()
    other_user = await UserRepository(session).add(
        google_id=fake_user.google_id,
        email=fake_user.email,
        first_name=fake_user.first_name,
        last_name=fake_user.last_name,
    )
    fake = ResumeFactory()
    resume = await ResumeRepository(session).add(
        {'name': fake.name}, other_user.id, fake.object_key, fake.size_bytes
    )
    await session.commit()

    return resume


@pytest_asyncio.fixture
async def other_application(
    session: AsyncSession, other_resume
) -> ApplicationRecord:
    """An application that belongs to another user."""
    application = await ApplicationRepository(session).add(
        other_resume.user_id, asdict(ApplicationFactory())
    )
    await session.commit()

    return application


@pytest.mark.asyncio
async def test_create_application(authenticated_client, session, user, resume):
    data = ApplicationCreate(**asdict(ApplicationFactory(resume_id=resume.id)))

    response = authenticated_client.post(
        '/applications/', json=data.model_dump(mode='json')
    )

    assert response.status_code == status.HTTP_201_CREATED

    await session.rollback()  # fails below if the service didn't commit
    stored = await ApplicationRepository(session).get_by_id(
        user.id, response.json()['id']
    )

    assert stored is not None
    assert stored.user_id == user.id
    # Same schema on both sides, so every field sent is compared.
    sent_fields = set(ApplicationCreate.model_fields)
    assert ApplicationCreate(**stored.model_dump(include=sent_fields)) == data


@pytest.mark.asyncio
async def test_create_application_defaults(
    authenticated_client, session, user
):
    response = authenticated_client.post(
        '/applications/', json={'title': 'Backend developer'}
    )

    assert response.status_code == status.HTTP_201_CREATED

    await session.rollback()
    stored = await ApplicationRepository(session).get_by_id(
        user.id, response.json()['id']
    )

    assert stored is not None
    assert stored.status == Status.SAVED
    assert stored.currency_code == 'BRL'
    assert stored.salary_period == SalaryPeriod.MONTHLY


@pytest.mark.parametrize(
    'body',
    [
        {},
        {'title': ''},
        {'title': 'Dev', 'status': 'unknown'},
        {
            'title': 'Dev',
            'applied_at': (date.today() + timedelta(days=1)).isoformat(),
        },
        {'title': 'Dev', 'offered_salary_min': 2, 'offered_salary_max': 1},
        {'title': 'Dev', 'expected_salary_min': 2, 'expected_salary_max': 1},
    ],
)
def test_create_application_with_invalid_data(authenticated_client, body):
    response = authenticated_client.post('/applications/', json=body)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_create_application_with_resume_of_other_user(
    authenticated_client, other_resume
):
    response = authenticated_client.post(
        '/applications/',
        json={'title': 'Dev', 'resume_id': str(other_resume.id)},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_create_application_unauthenticated(client):
    response = client.post('/applications/', json={'title': 'Dev'})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_application_by_id(authenticated_client, application):
    response = authenticated_client.get(f'/applications/{application.id}')

    assert response.status_code == status.HTTP_200_OK
    assert ApplicationPublic.model_validate(
        response.json()
    ) == ApplicationPublic(**application.model_dump())


def test_get_application_by_id_not_found(authenticated_client):
    response = authenticated_client.get(f'/applications/{uuid4()}')

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_application_by_id_of_other_user(
    authenticated_client, other_application
):
    response = authenticated_client.get(
        f'/applications/{other_application.id}'
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio
async def test_get_application_list(
    authenticated_client, session, user, application, other_application
):
    newer = await ApplicationRepository(session).add(
        user.id, asdict(ApplicationFactory())
    )
    await session.commit()

    response = authenticated_client.get('/applications/')

    assert response.status_code == status.HTTP_200_OK
    # Newest first, without the other user's application.
    assert [a['id'] for a in response.json()] == [
        str(newer.id),
        str(application.id),
    ]


def test_get_application_list_empty(authenticated_client):
    response = authenticated_client.get('/applications/')

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


@pytest.mark.asyncio
async def test_update_application(authenticated_client, session, application):
    changes = {
        'title': 'New title',
        'location': 'Recife',
        'description': 'New description',
        'status': 'offer',
        'notes': None,
    }

    response = authenticated_client.patch(
        f'/applications/{application.id}', json=changes
    )

    assert response.status_code == status.HTTP_200_OK

    await session.rollback()  # fails below if the service didn't commit
    stored = await ApplicationRepository(session).get_by_id(
        application.user_id, application.id
    )

    assert stored is not None
    assert stored.updated_at > application.updated_at
    # Fields that weren't sent keep their values.
    assert stored == application.model_copy(
        update={
            **changes,
            'status': Status.OFFER,
            'updated_at': stored.updated_at,
        }
    )


def test_update_application_with_empty_body(authenticated_client, application):
    response = authenticated_client.patch(
        f'/applications/{application.id}', json={}
    )

    assert response.status_code == status.HTTP_200_OK
    assert ApplicationPublic.model_validate(
        response.json()
    ) == ApplicationPublic(**application.model_dump())


@pytest.mark.parametrize('field', ['title', 'status'])
@pytest.mark.parametrize('value', [None, ''])
def test_update_application_required_fields_cant_be_empty(
    authenticated_client, application, field, value
):
    response = authenticated_client.patch(
        f'/applications/{application.id}', json={field: value}
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()['detail'][0]['loc'][1] == field


@pytest.mark.parametrize('salary_type', ['offered', 'expected'])
def test_update_application_checks_salary_against_stored_value(
    authenticated_client, application, salary_type
):
    stored_max = getattr(application, f'{salary_type}_salary_max')

    response = authenticated_client.patch(
        f'/applications/{application.id}',
        json={f'{salary_type}_salary_min': str(stored_max + 1)},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_update_application_with_resume_of_other_user(
    authenticated_client, application, other_resume
):
    response = authenticated_client.patch(
        f'/applications/{application.id}',
        json={'resume_id': str(other_resume.id)},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_application_of_other_user(
    authenticated_client, other_application
):
    response = authenticated_client.patch(
        f'/applications/{other_application.id}', json={'title': 'New title'}
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio
async def test_delete_application(authenticated_client, session, application):
    response = authenticated_client.delete(f'/applications/{application.id}')

    assert response.status_code == status.HTTP_204_NO_CONTENT

    await session.rollback()  # fails below if the service didn't commit
    stored = await ApplicationRepository(session).get_by_id(
        application.user_id, application.id
    )
    assert stored is None


@pytest.mark.asyncio
async def test_delete_application_of_other_user(
    authenticated_client, session, other_application
):
    response = authenticated_client.delete(
        f'/applications/{other_application.id}'
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND

    await session.rollback()
    stored = await ApplicationRepository(session).get_by_id(
        other_application.user_id, other_application.id
    )
    assert stored == other_application
