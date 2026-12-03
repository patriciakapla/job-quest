import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from testcontainers.postgres import PostgresContainer

from job_quest.core.database import get_session
from job_quest.core.security import get_current_user
from job_quest.main import app
from job_quest.repositories.application_repository import ApplicationRepository
from job_quest.repositories.resume_repository import ResumeRepository
from job_quest.repositories.user_repository import UserRepository
from job_quest.schemas.application_schemas import ApplicationRecord
from job_quest.schemas.resume_schemas import ResumeRecord
from job_quest.schemas.user_schemas import UserRecord
from tests.factories.application_factory import ApplicationFactory
from tests.factories.resume_factory import ResumeFactory
from tests.factories.user_factory import UserFactory

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(session):
    def get_session_override():
        return session

    with TestClient(app) as client:
        app.dependency_overrides[get_session] = get_session_override
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def authenticated_client(client, user):
    def override_get_current_user():
        return user

    app.dependency_overrides[get_current_user] = override_get_current_user

    yield client

    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(scope='session')
def engine():
    with PostgresContainer('postgres:17', driver='psycopg') as postgres:
        url = postgres.get_connection_url()
        # Build the schema with the real migrations, once per test run.
        # Subprocess because env.py calls asyncio.run(), which can't run
        # inside pytest-asyncio's event loop.
        subprocess.run(
            [sys.executable, '-m', 'alembic', 'upgrade', 'head'],
            cwd=PROJECT_ROOT,
            env={**os.environ, 'DATABASE_URL': url},
            check=True,
        )
        yield create_async_engine(url)


@pytest_asyncio.fixture
async def session(engine):
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session

    # Empty every table (except alembic_version) so each test starts clean.
    async with engine.begin() as conn:
        tables = (
            await conn.execute(
                text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public'
                    AND tablename <> 'alembic_version';
            """)
            )
        ).scalars()
        await conn.execute(text(f'TRUNCATE {", ".join(tables)} CASCADE;'))


@pytest_asyncio.fixture
async def user(session: AsyncSession) -> UserRecord:
    fake = UserFactory()
    user = await UserRepository(session).add(
        google_id=fake.google_id,
        email=fake.email,
        first_name=fake.first_name,
        last_name=fake.last_name,
    )
    # Commit so the test's own statements run in a new transaction. now() is
    # the transaction's start time, so updated_at can only change after this.
    await session.commit()

    return user


@pytest_asyncio.fixture
async def resume(session: AsyncSession, user) -> ResumeRecord:
    fake = ResumeFactory()
    resume = await ResumeRepository(session).add(
        {'name': fake.name}, user.id, fake.object_key, fake.size_bytes
    )
    await session.commit()

    return resume


@pytest_asyncio.fixture
async def application(
    session: AsyncSession, resume, user
) -> ApplicationRecord:
    fake = ApplicationFactory(resume_id=resume.id)
    application = await ApplicationRepository(session).add(
        user.id, asdict(fake)
    )
    await session.commit()

    return application
