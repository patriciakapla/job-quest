from pathlib import Path

from alembic import op

SQL_DIR = Path(__file__).parent / 'versions' / 'sql'


def run_sql_file(filename: str) -> None:
    file_path = SQL_DIR / filename
    if not file_path.exists():
        raise FileNotFoundError(f'Migration SQL file not found: {file_path}')

    raw_sql = file_path.read_text(encoding='utf-8')

    # Send the whole file to Postgres in one go instead of splitting on ';'
    # (which breaks $func$ ... $func$ bodies). psycopg allows several
    # statements in one execute() as long as no parameters are passed, and
    # no_parameters=True makes SQLAlchemy call cursor.execute(sql) without
    # any, so ':' and '%' in the file are left untouched.
    connection = op.get_bind().execution_options(no_parameters=True)
    connection.exec_driver_sql(raw_sql)
