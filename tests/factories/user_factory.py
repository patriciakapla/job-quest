from dataclasses import dataclass
from datetime import date

from factory.base import Factory
from factory.faker import Faker


@dataclass
class FakeUser:
    """Fake input data for a user; not a database row."""

    google_id: str
    email: str
    first_name: str
    last_name: str
    birth_date: date | None = None


class UserFactory(Factory):
    class Meta:
        model = FakeUser

    first_name = Faker('first_name')
    last_name = Faker('last_name')
    email = Faker('ascii_email')
    google_id = Faker('numerify', text='#####################')
    birth_date = Faker('date_object')
