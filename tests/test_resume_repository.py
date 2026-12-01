from uuid import uuid4

import pytest

from job_quest.repositories.resume_repository import ResumeRepository
from job_quest.repositories.user_repository import UserRepository
from tests.factories.resume_factory import ResumeFactory
from tests.factories.user_factory import UserFactory


async def add_user(session):
    fake = UserFactory()
    return await UserRepository(session).add(
        google_id=fake.google_id,
        email=fake.email,
        first_name=fake.first_name,
        last_name=fake.last_name,
    )


async def add_resume(session, user_id, size_bytes=None):
    fake = ResumeFactory()
    return await ResumeRepository(session).add(
        {'name': fake.name},
        user_id,
        fake.object_key,
        size_bytes or fake.size_bytes,
    )


@pytest.mark.asyncio
async def test_add_returns_the_new_row(session, user):
    fake = ResumeFactory()

    resume = await ResumeRepository(session).add(
        {'name': fake.name}, user.id, fake.object_key, fake.size_bytes
    )

    assert resume.user_id == user.id
    assert resume.name == fake.name
    assert resume.object_key == fake.object_key
    assert resume.size_bytes == fake.size_bytes
    # Filled in by the database:
    assert resume.id is not None
    assert resume.uploaded_at is not None


@pytest.mark.asyncio
async def test_add_without_name_stores_null(session, user):
    fake = ResumeFactory()

    resume = await ResumeRepository(session).add(
        {'name': None}, user.id, fake.object_key, fake.size_bytes
    )

    assert resume.name is None


@pytest.mark.asyncio
async def test_get_by_id_finds_the_resume(session, resume):
    found = await ResumeRepository(session).get_by_id(
        resume.user_id, resume.id
    )

    assert found == resume


@pytest.mark.asyncio
async def test_get_by_id_returns_none_for_unknown_id(session, user):
    found = await ResumeRepository(session).get_by_id(user.id, uuid4())

    assert found is None


@pytest.mark.asyncio
async def test_get_by_id_ignores_other_users_resume(session, resume):
    other_user = await add_user(session)

    found = await ResumeRepository(session).get_by_id(other_user.id, resume.id)

    assert found is None


@pytest.mark.asyncio
async def test_get_user_resumes_returns_only_that_users(session, user):
    other_user = await add_user(session)
    mine = [await add_resume(session, user.id) for _ in range(2)]
    await add_resume(session, other_user.id)

    found = await ResumeRepository(session).get_user_resumes(user.id)

    assert sorted(found, key=lambda r: r.id) == sorted(
        mine, key=lambda r: r.id
    )


@pytest.mark.asyncio
async def test_delete_removes_the_resume(session, resume):
    repo = ResumeRepository(session)

    await repo.delete(resume.user_id, resume.id)

    assert await repo.get_by_id(resume.user_id, resume.id) is None


@pytest.mark.asyncio
async def test_delete_ignores_other_users_resume(session, resume):
    repo = ResumeRepository(session)
    other_user = await add_user(session)

    await repo.delete(other_user.id, resume.id)

    assert await repo.get_by_id(resume.user_id, resume.id) == resume


@pytest.mark.asyncio
async def test_check_storage_usage_sums_only_that_users(session, user):
    other_user = await add_user(session)
    sizes = [100, 250]
    for size in sizes:
        await add_resume(session, user.id, size_bytes=size)
    await add_resume(session, other_user.id, size_bytes=1000)

    usage = await ResumeRepository(session).check_storage_usage(user.id)

    assert usage == sum(sizes)


@pytest.mark.asyncio
async def test_check_storage_usage_is_zero_without_resumes(session, user):
    usage = await ResumeRepository(session).check_storage_usage(user.id)

    assert usage == 0
