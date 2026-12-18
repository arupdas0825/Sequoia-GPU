from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreateProject(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=255)
    event_date: date | None = None


class Selection(BaseModel):
    photo_ids: list[int] = Field(min_length=1)
    action: str = Field(pattern="^(keep|unkeep|trash|restore)$")


class BatchInfo(BaseModel):
    key: UUID
    paths: list[str] = Field(min_length=1, max_length=20)
