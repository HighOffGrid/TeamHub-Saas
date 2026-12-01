from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.membership import RoleEnum


class MembershipCreate(BaseModel):
    user_email: EmailStr
    role: RoleEnum = RoleEnum.member


class MembershipUpdateRole(BaseModel):
    role: RoleEnum


class MembershipOut(BaseModel):
    id: str
    user_id: str
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    organization_id: str
    role: RoleEnum
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)
