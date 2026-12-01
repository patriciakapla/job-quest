from dataclasses import dataclass

from factory.base import Factory
from factory.faker import Faker


@dataclass
class FakeResume:
    """Fake input data for a resume; not a database row."""

    name: str | None
    object_key: str
    size_bytes: int


class ResumeFactory(Factory):
    class Meta:
        model = FakeResume

    name = Faker('file_name', extension='pdf')
    object_key = Faker('uuid4')
    size_bytes = Faker('pyint', min_value=1, max_value=2 * 1024 * 1024)
