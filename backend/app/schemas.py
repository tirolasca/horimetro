"""Contratos de entrada e saída da API (validação com Pydantic)."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from . import settings

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Discipline = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Password = Annotated[str, StringConstraints(min_length=settings.MIN_PASSWORD_LENGTH, max_length=128)]
Role = Literal["admin", "manager", "viewer"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginIn(Strict):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class PasswordChangeIn(Strict):
    current_password: str
    new_password: Password


class UserIn(Strict):
    name: Name
    email: Email
    password: Password
    role: Role = "viewer"


class UserPatch(Strict):
    name: Name | None = None
    role: Role | None = None
    is_active: bool | None = None
    password: Password | None = None


class ProjectIn(Strict):
    name: Name
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def _dates(self):
        if self.end_date < self.start_date:
            raise ValueError("a data de fim não pode ser anterior ao início")
        return self


class ProjectPatch(Strict):
    name: Name | None = None
    start_date: date | None = None
    end_date: date | None = None


class BudgetIn(Strict):
    budget_hours: Annotated[float, Field(gt=0, le=1_000_000)]


class PersonPatch(Strict):
    weekly_capacity: Annotated[float, Field(gt=0, le=168)]


class TimeEntryIn(Strict):
    project_id: int
    discipline: Discipline
    person: Name
    date: date
    hours: Annotated[float, Field(gt=0)]

    @model_validator(mode="after")
    def _limit(self):
        if self.hours > settings.MAX_HOURS_PER_ENTRY:
            raise ValueError(f"horas acima do limite de {settings.MAX_HOURS_PER_ENTRY:g} h por lançamento")
        return self
