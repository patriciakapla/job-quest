"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union
from pathlib import Path
from migrations.sql_runner import run_sql_file

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: Union[str, Sequence[str], None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}

BASE_NAME = Path(__file__).stem

def upgrade() -> None:
    run_sql_file(f"{BASE_NAME}_up.sql")


def downgrade() -> None:
    run_sql_file(f"{BASE_NAME}_down.sql")
