"""Authentication API schemas."""

from datetime import datetime
from typing import List, Optional

from dbgpt._private.pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., description="Login username")
    password: str = Field(..., description="Login password")


class UserResponse(BaseModel):
    user_id: str
    username: str
    user_no: Optional[str] = None
    user_channel: str = "local"
    role: str = "normal"
    nick_name: Optional[str] = None
    real_name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False
    roles: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)


class LoginResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    expires_at: int
    user: UserResponse


class AdminUserCreateRequest(BaseModel):
    username: str
    password: str
    nick_name: Optional[str] = None
    real_name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    role_codes: List[str] = Field(default_factory=lambda: ["viewer"])
    is_active: bool = True
    is_superuser: bool = False


class AdminUserUpdateRequest(BaseModel):
    username: Optional[str] = None
    nick_name: Optional[str] = None
    real_name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    role_codes: Optional[List[str]] = None
    is_active: Optional[bool] = None
    is_superuser: Optional[bool] = None


class ResetPasswordRequest(BaseModel):
    password: str


class RoleResponse(BaseModel):
    role_code: str
    role_name: str
    description: Optional[str] = None
    is_builtin: bool = False
    permissions: List[str] = Field(default_factory=list)


class RoleCreateRequest(BaseModel):
    role_code: str
    role_name: str
    description: Optional[str] = None
    permissions: List[str] = Field(default_factory=list)


class RoleUpdateRequest(BaseModel):
    role_name: Optional[str] = None
    description: Optional[str] = None
    permissions: Optional[List[str]] = None


class PermissionResponse(BaseModel):
    permission_code: str
    permission_name: str
    resource: str
    action: str
    description: Optional[str] = None
    is_builtin: bool = False


class SetRolePermissionsRequest(BaseModel):
    permission_codes: List[str] = Field(default_factory=list)


class AuditLogResponse(BaseModel):
    id: int
    operator_user_id: Optional[str] = None
    action: str
    resource: str
    resource_id: Optional[str] = None
    detail: Optional[str] = None
    ip: Optional[str] = None
    user_agent: Optional[str] = None
    gmt_created: Optional[datetime] = None
