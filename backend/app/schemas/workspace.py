from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    plan_tier: str = "enterprise"


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    owner_id: str
    plan_tier: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceCreate(BaseModel):
    organization_id: str
    name: str = Field(min_length=2, max_length=120)
    default_ai_provider: str = "fallback"
    max_query_rows: int = Field(default=1000, ge=10, le=50000)
    require_query_approval: bool = False


class WorkspaceSettingsUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    default_ai_provider: Optional[str] = None
    max_query_rows: Optional[int] = Field(default=None, ge=10, le=50000)
    require_query_approval: Optional[bool] = None


class WorkspaceResponse(BaseModel):
    id: str
    organization_id: str
    name: str
    slug: str
    default_ai_provider: str
    max_query_rows: int
    require_query_approval: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)


class DepartmentResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InvitationCreate(BaseModel):
    email: EmailStr
    role: str = Field(default="analyst", pattern="^(admin|manager|analyst|viewer)$")


class InvitationAccept(BaseModel):
    token: str


class MemberRoleUpdate(BaseModel):
    role: str = Field(pattern="^(admin|manager|analyst|viewer)$")
    department_id: Optional[str] = None


class MemberResponse(BaseModel):
    id: str
    workspace_id: str
    user_id: str
    role: str
    department_id: Optional[str] = None
    email: Optional[str] = None
    full_name: Optional[str] = None
