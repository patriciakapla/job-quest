from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from job_quest.exceptions import InvalidSalaryRangeError
from job_quest.schemas.base import BlankToNullModel
from job_quest.schemas.enums import SalaryPeriod, Status


class ApplicationRecord(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    resume_id: UUID | None
    company: str | None
    location: str | None
    description: str | None
    notes: str | None
    technologies: list[str] | None
    currency_code: str | None
    salary_period: SalaryPeriod | None
    offered_salary_min: Decimal | None
    offered_salary_max: Decimal | None
    expected_salary_min: Decimal | None
    expected_salary_max: Decimal | None
    job_posting_url: str | None
    source_platform: str | None
    applied_at: date | None
    created_at: datetime
    updated_at: datetime
    status: Status
    custom_status: str | None


class ApplicationPublic(BaseModel):
    id: UUID
    title: str
    resume_id: UUID | None
    company: str | None
    location: str | None
    description: str | None
    notes: str | None
    technologies: list[str] | None
    currency_code: str | None
    salary_period: SalaryPeriod | None
    offered_salary_min: Decimal | None
    offered_salary_max: Decimal | None
    expected_salary_min: Decimal | None
    expected_salary_max: Decimal | None
    job_posting_url: str | None
    source_platform: str | None
    applied_at: date | None
    created_at: datetime
    updated_at: datetime
    status: Status
    custom_status: str | None


class ApplicationCreate(BlankToNullModel):
    model_config = ConfigDict(
        extra='forbid', str_strip_whitespace=True, use_enum_values=True
    )

    title: str = Field(min_length=1, max_length=150)
    resume_id: UUID | None = None
    company: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    description: str | None = None
    notes: str | None = None
    technologies: list[str] | None = Field(default=None, max_length=20)
    currency_code: str | None = Field(
        default='BRL', min_length=3, max_length=3, validate_default=True
    )
    salary_period: SalaryPeriod | None = Field(
        default=SalaryPeriod.MONTHLY, validate_default=True
    )
    offered_salary_min: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    offered_salary_max: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    expected_salary_min: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    expected_salary_max: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    job_posting_url: str | None = None
    source_platform: str | None = Field(default=None, max_length=100)
    applied_at: date | None = None
    status: Status = Field(default=Status.SAVED, validate_default=True)
    custom_status: str | None = Field(default=None, max_length=50)

    @model_validator(mode='after')
    def validate_salary_range(self):
        ranges = {
            'expected': (self.expected_salary_min, self.expected_salary_max),
            'offered': (self.offered_salary_min, self.offered_salary_max),
        }

        for salary_type, (minimum, maximum) in ranges.items():
            if (
                minimum is not None
                and maximum is not None
                and maximum < minimum
            ):
                raise InvalidSalaryRangeError(salary_type)

        return self

    @field_validator('applied_at')
    @classmethod
    def applied_at_cant_be_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Application date can't be a future date")
        return value


class ApplicationUpdate(BlankToNullModel):
    model_config = ConfigDict(
        extra='forbid', str_strip_whitespace=True, use_enum_values=True
    )

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )
    resume_id: UUID | None = None
    company: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=100)
    description: str | None = None
    notes: str | None = None
    technologies: list[str] | None = Field(default=None, max_length=20)
    currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    salary_period: SalaryPeriod | None = None
    offered_salary_min: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    offered_salary_max: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    expected_salary_min: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    expected_salary_max: Decimal | None = Field(
        default=None, max_digits=12, decimal_places=2, ge=0
    )
    job_posting_url: str | None = None
    source_platform: str | None = Field(default=None, max_length=100)
    applied_at: date | None = None
    status: Status | None = None
    custom_status: str | None = Field(default=None, max_length=50)

    @model_validator(mode='after')
    def validate_salary_range(self):
        ranges = {
            'expected': (self.expected_salary_min, self.expected_salary_max),
            'offered': (self.offered_salary_min, self.offered_salary_max),
        }

        for salary_type, (minimum, maximum) in ranges.items():
            if (
                minimum is not None
                and maximum is not None
                and maximum < minimum
            ):
                raise InvalidSalaryRangeError(salary_type)
        return self

    @field_validator('title', 'status')
    @classmethod
    def required_fields_cant_be_null(cls, value):
        if value is None:
            raise ValueError("Required field can't be empty")
        return value

    @field_validator('applied_at')
    @classmethod
    def applied_at_cant_be_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Application date can't be a future date")
        return value
