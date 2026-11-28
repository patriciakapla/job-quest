"""initial migration

Revision ID: 17de2eab54fd
Revises:
Create Date: 2026-08-11 19:30:27.292786

"""

from pathlib import Path
from typing import Sequence, Union

from migrations.sql_runner import run_sql_file

# revision identifiers, used by Alembic.
revision: str = '17de2eab54fd'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BASE_NAME = Path(__file__).stem


def upgrade() -> None:
    run_sql_file(f'{BASE_NAME}_up.sql')


def downgrade() -> None:
    run_sql_file(f'{BASE_NAME}_down.sql')
