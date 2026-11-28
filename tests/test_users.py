from datetime import date, timedelta
from uuid import uuid4

import pytest
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from job_quest.exceptions import UserNotFoundError
from job_quest.repositories.user_repository import UserRepository
from job_quest.schemas.user_schemas import UserUpdate
from job_quest.services.user_service import UserService
from tests.factories.user_factory import UserFactory


@pytest.mark.asyncio
async def test_update_user(authenticated_client, session: AsyncSession, user):

    updated_user = UserFactory()

    birth_date_json = updated_user.birth_date.isoformat()

    response = authenticated_client.patch(
        '/user/me',
        json={
            'first_name': updated_user.first_name,
            'last_name': updated_user.last_name,
            'birth_date': birth_date_json,
        },
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()['first_name'] == updated_user.first_name
    assert response.json()['last_name'] == updated_user.last_name
    assert response.json()['birth_date'] == birth_date_json

    # The fixture's user is a snapshot; read the row again to see the change.
    await session.rollback()  # fails below if the service didn't commit
    stored = await UserRepository(session).get_by_id(user.id)

    assert stored is not None
    assert stored.first_name == updated_user.first_name
    assert stored.last_name == updated_user.last_name
    assert stored.birth_date == updated_user.birth_date


def test_update_user_unauthenticated(client):

    updated_user = UserFactory()

    birth_date_json = updated_user.birth_date.isoformat()

    response = client.patch(
        '/user/me',
        json={
            'first_name': updated_user.first_name,
            'last_name': updated_user.last_name,
            'birth_date': birth_date_json,
        },
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_update_user_with_empty_string_name(authenticated_client):

    updated_user = UserFactory()

    birth_date_json = updated_user.birth_date.isoformat()

    response = authenticated_client.patch(
        '/user/me',
        json={
            'first_name': '',
            'last_name': updated_user.last_name,
            'birth_date': birth_date_json,
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_update_user_with_null_name(authenticated_client):

    updated_user = UserFactory()

    birth_date_json = updated_user.birth_date.isoformat()

    response = authenticated_client.patch(
        '/user/me',
        json={
            'first_name': None,
            'last_name': updated_user.last_name,
            'birth_date': birth_date_json,
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()['detail'][0]['loc'][1] == 'first_name'
    assert (
        response.json()['detail'][0]['msg']
        == 'Value error, Name cannot be empty.'
    )


def test_update_user_with_null_last_name(authenticated_client):

    updated_user = UserFactory()

    birth_date_json = updated_user.birth_date.isoformat()

    response = authenticated_client.patch(
        '/user/me',
        json={
            'first_name': updated_user.first_name,
            'last_name': None,
            'birth_date': birth_date_json,
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()['detail'][0]['loc'][1] == 'last_name'
    assert (
        response.json()['detail'][0]['msg']
        == 'Value error, Name cannot be empty.'
    )


def test_update_user_with_future_birth_date(authenticated_client):

    updated_user = UserFactory()

    future_birth_date = (date.today() + timedelta(days=1)).isoformat()
    response = authenticated_client.patch(
        '/user/me',
        json={
            'first_name': updated_user.first_name,
            'last_name': updated_user.last_name,
            'birth_date': future_birth_date,
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()['detail'][0]['loc'][1] == 'birth_date'
    assert (
        response.json()['detail'][0]['msg']
        == 'Value error, Birth date cannot be in the future.'
    )


@pytest.mark.asyncio
async def test_delete_user(authenticated_client, session: AsyncSession, user):
    response = authenticated_client.delete('/user/me')

    assert response.status_code == status.HTTP_204_NO_CONTENT

    await session.rollback()  # fails below if the service didn't commit

    assert await UserRepository(session).get_by_id(user.id) is None


def test_delete_user_unauthenticated(client):
    response = client.delete('/user/me')

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
async def test_update_raises_when_user_no_longer_exists(session: AsyncSession):
    service = UserService(session)

    with pytest.raises(UserNotFoundError):
        await service.update(uuid4(), UserUpdate(first_name='Kyasuka'))
