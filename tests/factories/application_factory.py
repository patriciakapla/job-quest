from dataclasses import dataclass
from datetime import date
from uuid import UUID

from factory.base import Factory
from factory.declarations import LazyAttribute
from factory.faker import Faker

from job_quest.schemas.enums import SalaryPeriod, Status


@dataclass
class FakeApplication:
    """Fake input data for an application; not a database row."""

    title: str
    company: str | None
    location: str | None
    description: str | None
    notes: str | None
    technologies: list[str] | None
    currency_code: str | None
    salary_period: str | None
    offered_salary_min: int | None
    offered_salary_max: int | None
    expected_salary_min: int | None
    expected_salary_max: int | None
    job_posting_url: str | None
    source_platform: str | None
    applied_at: date | None
    status: str
    custom_status: str | None = None
    resume_id: UUID | None = None


class ApplicationFactory(Factory):
    class Meta:
        model = FakeApplication

    title = Faker('sentence', nb_words=4)
    company = Faker('company')
    location = Faker('city')
    description = Faker('text')
    notes = Faker('text')
    technologies = Faker('words', nb=3)
    currency_code = Faker('currency_code')
    salary_period = Faker(
        'random_element', elements=[period.value for period in SalaryPeriod]
    )
    offered_salary_min = Faker('pyint', min_value=1, max_value=1_000_000)
    offered_salary_max = LazyAttribute(lambda a: a.offered_salary_min + 1000)
    expected_salary_min = Faker('pyint', min_value=1, max_value=1_000_000)
    expected_salary_max = LazyAttribute(lambda a: a.expected_salary_min + 1000)
    job_posting_url = Faker('url')
    source_platform = Faker('company')
    applied_at = Faker('date_between', start_date='-30d', end_date='today')
    status = Faker(
        'random_element', elements=[status.value for status in Status]
    )
