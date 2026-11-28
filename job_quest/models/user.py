from datetime import date, datetime
from uuid import UUID

from sqlalchemy import ARRAY, DateTime, String, Text, func, text
from sqlalchemy.dialects.postgresql import CITEXT, DOMAIN
from sqlalchemy.orm import Mapped, mapped_as_dataclass, mapped_column

from job_quest.models.base import table_registry

domain_email = DOMAIN(
    'domain_email',
    CITEXT(),
    create_type=False,
)


@mapped_as_dataclass(table_registry)
class User:
    __tablename__ = 'users'

    id: Mapped[UUID] = mapped_column(
        init=False, primary_key=True, server_default=text('gen_random_uuid()')
    )
    google_id: Mapped[str] = mapped_column(unique=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(
        domain_email, unique=True, nullable=False
    )
    birth_date: Mapped[date | None] = mapped_column(default=None)
    custom_status: Mapped[list[str] | None] = mapped_column(
        ARRAY(Text), nullable=True, default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), init=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        server_default=func.now(),
        onupdate=func.now(),
        # NOTE: make the update on db side? (server_onupdate=FetchedValue()
        # and create function on migrations (op.execute(CREATE SQL FUNCTION)))
    )
    # TODO: RELATIONSHIP job_application: Mapped[list[Application]]
    # TODO: RELATIONSHIP resume: Mapped[list[Resume]]
