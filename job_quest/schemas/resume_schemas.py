from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from job_quest.schemas.base import BlankToNullModel


class ResumeRecord(BaseModel):
    """A full row of the resumes table as returned by ResumeRepository"""

    id: UUID
    user_id: UUID
    name: str | None
    object_key: str
    size_bytes: int
    uploaded_at: datetime


class ResumePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str | None
    size_bytes: int
    uploaded_at: datetime


class ResumeCreate(BlankToNullModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str | None = Field(default=None, min_length=1, max_length=150)


class ResumeUpdate(BlankToNullModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=150)
