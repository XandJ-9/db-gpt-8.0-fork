"""Administration APIs for local users, roles, permissions, and audit logs."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from dbgpt.util.pagination_utils import PaginationResult
from dbgpt_serve.auth.permission import require_permission
from dbgpt_serve.auth.schemas import (
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    AuditLogResponse,
    PermissionResponse,
    ResetPasswordRequest,
    RoleCreateRequest,
    RoleResponse,
    RoleUpdateRequest,
    SetRolePermissionsRequest,
    UserResponse,
)
from dbgpt_serve.auth.service import auth_service
from dbgpt_serve.core import Result
from dbgpt_serve.utils.auth import UserRequest

router = APIRouter()


def _audit_context(request: Request) -> tuple[Optional[str], Optional[str]]:
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return client_ip, user_agent


@router.get(
    "/v1/admin/users",
    response_model=Result[PaginationResult[UserResponse]],
)
async def list_users(
    keyword: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    _: UserRequest = Depends(require_permission("user:read")),
):
    return Result.succ(auth_service.list_users(keyword, page, page_size))


@router.post("/v1/admin/users", response_model=Result[UserResponse])
async def create_user(
    body: AdminUserCreateRequest,
    request: Request,
    user: UserRequest = Depends(require_permission("user:write")),
):
    try:
        created = auth_service.create_user(body)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="user.create",
        resource="user",
        resource_id=created.user_id,
        detail={"username": created.username},
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(created)


@router.patch("/v1/admin/users/{user_id}", response_model=Result[UserResponse])
async def update_user(
    user_id: str,
    body: AdminUserUpdateRequest,
    request: Request,
    user: UserRequest = Depends(require_permission("user:write")),
):
    try:
        updated = auth_service.update_user(user_id, body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="user.update",
        resource="user",
        resource_id=user_id,
        detail={"fields": list(body.__fields_set__)},
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(updated)


@router.delete("/v1/admin/users/{user_id}", response_model=Result[bool])
async def delete_user(
    user_id: str,
    request: Request,
    user: UserRequest = Depends(require_permission("user:write")),
):
    if user.user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    try:
        auth_service.delete_user(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="user.delete",
        resource="user",
        resource_id=user_id,
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(True)


@router.post("/v1/admin/users/{user_id}/reset-password", response_model=Result[bool])
async def reset_password(
    user_id: str,
    body: ResetPasswordRequest,
    request: Request,
    user: UserRequest = Depends(require_permission("user:write")),
):
    try:
        auth_service.reset_password(user_id, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="user.reset_password",
        resource="user",
        resource_id=user_id,
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(True)


@router.get("/v1/admin/roles", response_model=Result[List[RoleResponse]])
async def list_roles(
    _: UserRequest = Depends(require_permission("role:read")),
):
    return Result.succ(auth_service.list_roles())


@router.post("/v1/admin/roles", response_model=Result[RoleResponse])
async def create_role(
    body: RoleCreateRequest,
    request: Request,
    user: UserRequest = Depends(require_permission("role:write")),
):
    try:
        role = auth_service.create_role(body)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="role.create",
        resource="role",
        resource_id=role.role_code,
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(role)


@router.patch("/v1/admin/roles/{role_code}", response_model=Result[RoleResponse])
async def update_role(
    role_code: str,
    body: RoleUpdateRequest,
    request: Request,
    user: UserRequest = Depends(require_permission("role:write")),
):
    try:
        role = auth_service.update_role(role_code, body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="role.update",
        resource="role",
        resource_id=role_code,
        detail={"fields": list(body.__fields_set__)},
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(role)


@router.delete("/v1/admin/roles/{role_code}", response_model=Result[bool])
async def delete_role(
    role_code: str,
    request: Request,
    user: UserRequest = Depends(require_permission("role:write")),
):
    try:
        auth_service.delete_role(role_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="role.delete",
        resource="role",
        resource_id=role_code,
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(True)


@router.put(
    "/v1/admin/roles/{role_code}/permissions",
    response_model=Result[RoleResponse],
)
async def set_role_permissions(
    role_code: str,
    body: SetRolePermissionsRequest,
    request: Request,
    user: UserRequest = Depends(require_permission("role:write")),
):
    try:
        role = auth_service.set_role_permissions(role_code, body.permission_codes)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    ip, user_agent = _audit_context(request)
    auth_service.add_audit_log(
        operator_user_id=user.user_id,
        action="role.set_permissions",
        resource="role",
        resource_id=role_code,
        detail={"permissions": body.permission_codes},
        ip=ip,
        user_agent=user_agent,
    )
    return Result.succ(role)


@router.get("/v1/admin/permissions", response_model=Result[List[PermissionResponse]])
async def list_permissions(
    _: UserRequest = Depends(require_permission("permission:read")),
):
    return Result.succ(auth_service.list_permissions())


@router.get(
    "/v1/admin/audit-logs",
    response_model=Result[PaginationResult[AuditLogResponse]],
)
async def list_audit_logs(
    page: int = 1,
    page_size: int = 20,
    _: UserRequest = Depends(require_permission("audit:read")),
):
    return Result.succ(auth_service.list_audit_logs(page, page_size))
