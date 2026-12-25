from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    location: list[str | int]
    code: str
    message: str = "Valor inválido."


class ProblemDetails(BaseModel):
    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str
    code: str
    request_id: UUID
    timestamp: datetime
    errors: list[ValidationIssue] | None = None
    retry_after: int | None = Field(default=None, ge=0)
