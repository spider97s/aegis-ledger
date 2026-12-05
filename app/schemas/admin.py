from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.types.user_role import UserRole


class AdminUserOutput(BaseModel):
    id: UUID
    name: str
    role: UserRole

    model_config = ConfigDict(from_attributes=True)
