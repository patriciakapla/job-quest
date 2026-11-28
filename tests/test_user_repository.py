from uuid import uuid4

import pytest

from job_quest.repositories.user_repository import UserRepository
from tests.factories.user_factory import UserFactory


@pytest.mark.asyncio
async def test_add_returns_the_new_row(session):
    fake = UserFactory()

    user = await UserRepository(session).add(
        google_id=fake.google_id,
        email=fake.email,
        first_name=fake.first_name,
        last_name=fake.last_name,
    )

    assert user.google_id == fake.google_id
    assert user.email == fake.email
    assert user.first_name == fake.first_name
    assert user.last_name == fake.last_name
    # Filled in by the database:
    assert user.birth_date is None
    assert user.custom_status is None
    assert user.created_at == user.updated_at  # same now() in one INSERT


@pytest.mark.asyncio
async def test_update_changes_only_sent_columns(session, user):
    repo = UserRepository(session)

    updated = await repo.update(user.id, {'first_name': 'Kyasuka'})

    assert updated is not None
    assert updated.first_name == 'Kyasuka'
    assert updated.last_name == user.last_name
    assert updated.updated_at > user.updated_at


@pytest.mark.asyncio
async def test_get_by_google_id_finds_the_user(session, user):
    repo = UserRepository(session)

    assert user.google_id is not None
    found = await repo.get_by_google_id(user.google_id)

    assert found == user


@pytest.mark.asyncio
async def test_update_with_no_changes_returns_unchanged_row(session, user):
    repo = UserRepository(session)

    updated = await repo.update(user.id, {})

    assert updated == user


@pytest.mark.asyncio
async def test_update_ignores_columns_not_in_whitelist(session, user):
    repo = UserRepository(session)

    updated = await repo.update(
        user.id, {'id': uuid4(), 'first_name': 'Kyasuka'}
    )

    assert updated is not None
    assert updated.id == user.id
    assert updated.first_name == 'Kyasuka'


@pytest.mark.asyncio
async def test_get_by_id_returns_none_after_delete(session, user):
    repo = UserRepository(session)

    await repo.delete(user.id)

    assert await repo.get_by_id(user.id) is None
