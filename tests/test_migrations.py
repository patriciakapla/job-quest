import os
import subprocess
import sys

from sqlalchemy import create_engine, text

from tests.conftest import PROJECT_ROOT

# Everything a migration can create, one row per object.
SCHEMA_SNAPSHOT = """
    SELECT 'column', table_name || '.' || column_name || ' '
        || data_type || ' ' || is_nullable || ' '
        || coalesce(column_default, '')
    FROM information_schema.columns WHERE table_schema = 'public'
    UNION ALL
    SELECT 'constraint', conrelid::regclass || '.' || conname || ' '
        || pg_get_constraintdef(oid)
    FROM pg_constraint
    WHERE connamespace = 'public'::regnamespace AND contype <> 'n'
    UNION ALL
    SELECT 'index', indexdef FROM pg_indexes WHERE schemaname = 'public'
    UNION ALL
    SELECT 'type', typname FROM pg_type
    WHERE typnamespace = 'public'::regnamespace AND typtype IN ('e', 'd')
    UNION ALL
    SELECT 'function', proname FROM pg_proc
    WHERE pronamespace = 'public'::regnamespace
    UNION ALL
    SELECT 'trigger', tgname FROM pg_trigger WHERE NOT tgisinternal
    UNION ALL
    SELECT 'extension', extname FROM pg_extension WHERE extname <> 'plpgsql'
    ORDER BY 1, 2;
"""


def _alembic(url: str, *args: str) -> None:
    subprocess.run(
        [sys.executable, '-m', 'alembic', *args],
        cwd=PROJECT_ROOT,
        env={**os.environ, 'DATABASE_URL': url},
        check=True,
        capture_output=True,
    )


def _snapshot(url: str) -> list[tuple[str, str]]:
    sync_engine = create_engine(url)
    try:
        with sync_engine.connect() as conn:
            return [tuple(row) for row in conn.execute(text(SCHEMA_SNAPSHOT))]
    finally:
        sync_engine.dispose()


def test_migrations_downgrade_and_upgrade_cleanly(engine):
    # Uses the shared test DB (already at head) and leaves it at head.
    url = engine.url.render_as_string(hide_password=False)
    at_head = _snapshot(url)

    _alembic(url, 'downgrade', 'base')
    leftovers = [
        row for row in _snapshot(url) if 'alembic_version' not in row[1]
    ]
    assert leftovers == [], 'down migrations left objects behind'

    _alembic(url, 'upgrade', 'head')
    assert _snapshot(url) == at_head, 'schema differs after down + up'
