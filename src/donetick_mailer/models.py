from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DonetickUser(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: int
    username: str = Field(min_length=1)
    display_name: str = Field(alias="displayName")
    email: str | None = None
    timezone: str | None = None

    @field_validator("username", "display_name", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @field_validator("email", "timezone", mode="before")
    @classmethod
    def blank_optional(cls, value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None


class Chore(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    description: str | None = None

    @field_validator("description", mode="before")
    @classmethod
    def blank_description(cls, value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None


class ReminderData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    type: str
    name: str = ""
    due_date: datetime | None = None
    assignee: str = ""
    assignee_username: str = ""

    @field_validator("name", "assignee", "assignee_username", mode="before")
    @classmethod
    def blank_text(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()


class WebhookEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str
    timestamp: datetime | None = None
    data: dict[str, object] = Field(default_factory=dict)
