"""Local authentication service."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import uuid
from typing import Any, Dict, List, Optional

from dbgpt._private.pydantic import model_to_dict
from dbgpt.util.pagination_utils import PaginationResult
from dbgpt_serve.auth.models import (
    AuthAuditLogEntity,
    AuthPermissionEntity,
    AuthRoleEntity,
    AuthUserDao,
    AuthUserEntity,
)
from dbgpt_serve.auth.schemas import (
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    AuditLogResponse,
    PermissionResponse,
    RoleCreateRequest,
    RoleResponse,
    RoleUpdateRequest,
    UserResponse,
)
from dbgpt_serve.utils.auth import UserRequest


DEFAULT_ADMIN_USERNAME = os.getenv("DBGPT_DEFAULT_ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.getenv("DBGPT_DEFAULT_ADMIN_PASSWORD", "admin123")
DEFAULT_TOKEN_TTL_SECONDS = int(os.getenv("DBGPT_AUTH_TOKEN_TTL_SECONDS", "86400"))

BUILTIN_PERMISSIONS = [
    ("admin:access", "Access admin console", "admin", "access"),
    ("user:read", "Read users", "user", "read"),
    ("user:write", "Write users", "user", "write"),
    ("role:read", "Read roles", "role", "read"),
    ("role:write", "Write roles", "role", "write"),
    ("permission:read", "Read permissions", "permission", "read"),
    ("audit:read", "Read audit logs", "audit", "read"),
    ("chat:use", "Use chat workspace", "chat", "use"),
    ("datasource:read", "Read data sources", "datasource", "read"),
    ("datasource:write", "Write data sources", "datasource", "write"),
    ("knowledge:read", "Read knowledge spaces", "knowledge", "read"),
    ("knowledge:write", "Write knowledge spaces", "knowledge", "write"),
]

BUILTIN_ROLES = {
    "super_admin": {
        "name": "Super Admin",
        "description": "Full system administrator",
        "permissions": [item[0] for item in BUILTIN_PERMISSIONS],
    },
    "admin": {
        "name": "Admin",
        "description": "User and role administrator",
        "permissions": [
            "admin:access",
            "user:read",
            "user:write",
            "role:read",
            "permission:read",
            "audit:read",
            "chat:use",
            "datasource:read",
            "knowledge:read",
        ],
    },
    "developer": {
        "name": "Developer",
        "description": "DB-GPT workspace developer",
        "permissions": [
            "chat:use",
            "datasource:read",
            "datasource:write",
            "knowledge:read",
            "knowledge:write",
        ],
    },
    "viewer": {
        "name": "Viewer",
        "description": "Read-only workspace user",
        "permissions": ["chat:use", "datasource:read", "knowledge:read"],
    },
}


def _secret() -> bytes:
    return os.getenv("DBGPT_AUTH_SECRET", "change-me-in-production").encode("utf-8")


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    iterations = 200_000
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, digest = password_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iterations),
        ).hex()
        return hmac.compare_digest(actual, digest)
    except Exception:
        return False


def user_to_response(
    user: AuthUserEntity,
    roles: Optional[List[str]] = None,
    permissions: Optional[List[str]] = None,
) -> UserResponse:
    return UserResponse(
        user_id=user.user_id,
        username=user.username,
        user_no=user.user_id,
        user_channel="local",
        role=user.role,
        nick_name=user.nick_name or user.username,
        real_name=user.real_name or user.nick_name or user.username,
        email=user.email,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        roles=roles or [],
        permissions=permissions or [],
    )


def user_to_request(
    user: AuthUserEntity,
    roles: Optional[List[str]] = None,
    permissions: Optional[List[str]] = None,
) -> UserRequest:
    return UserRequest(
        user_id=user.user_id,
        user_no=user.user_id,
        user_name=user.user_id,
        user_channel="local",
        role=user.role,
        nick_name=user.nick_name or user.username,
        real_name=user.real_name or user.nick_name or user.username,
        email=user.email,
        avatar_url=user.avatar_url,
        roles=roles or [],
        permissions=permissions or [],
        is_superuser=user.is_superuser,
    )


def role_to_response(role: AuthRoleEntity, permissions: List[str]) -> RoleResponse:
    return RoleResponse(
        role_code=role.role_code,
        role_name=role.role_name,
        description=role.description,
        is_builtin=role.is_builtin,
        permissions=permissions,
    )


def permission_to_response(permission: AuthPermissionEntity) -> PermissionResponse:
    return PermissionResponse(
        permission_code=permission.permission_code,
        permission_name=permission.permission_name,
        resource=permission.resource,
        action=permission.action,
        description=permission.description,
        is_builtin=permission.is_builtin,
    )


def audit_to_response(entity: AuthAuditLogEntity) -> AuditLogResponse:
    return AuditLogResponse(
        id=entity.id,
        operator_user_id=entity.operator_user_id,
        action=entity.action,
        resource=entity.resource,
        resource_id=entity.resource_id,
        detail=entity.detail,
        ip=entity.ip,
        user_agent=entity.user_agent,
        gmt_created=entity.gmt_created,
    )


class AuthService:
    """Local account and signed-token authentication."""

    def __init__(self):
        self._dao = AuthUserDao()

    def ensure_rbac_defaults(self, admin_user_id: Optional[str] = None) -> None:
        for code, name, resource, action in BUILTIN_PERMISSIONS:
            self._dao.ensure_permission(code, name, resource, action)
        for role_code, role in BUILTIN_ROLES.items():
            self._dao.ensure_role(
                role_code,
                role["name"],
                role["description"],
                is_builtin=True,
            )
            self._dao.set_role_permissions(role_code, role["permissions"])
        if admin_user_id:
            self._dao.set_user_roles(admin_user_id, ["super_admin"])

    def ensure_default_admin(self) -> None:
        user = self._dao.get_by_username(DEFAULT_ADMIN_USERNAME)
        if user:
            if not user.is_superuser:
                self._dao.update_user(user.user_id, is_superuser=True)
            self.ensure_rbac_defaults(user.user_id)
            return
        user = self._dao.create_user(
            user_id="admin",
            username=DEFAULT_ADMIN_USERNAME,
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            role="admin",
            nick_name="admin",
            real_name="admin",
            is_superuser=True,
        )
        self.ensure_rbac_defaults(user.user_id)

    def authenticate(self, username: str, password: str) -> AuthUserEntity:
        self.ensure_default_admin()
        user = self._dao.get_by_username(username)
        if not user or not user.is_active:
            raise ValueError("Invalid username or password")
        if not verify_password(password, user.password_hash):
            raise ValueError("Invalid username or password")
        return user

    def create_token(self, user: AuthUserEntity) -> tuple[str, int]:
        roles = self._dao.get_user_roles(user.user_id)
        permissions = self._dao.get_user_permissions(user.user_id)
        expires_at = int(time.time()) + DEFAULT_TOKEN_TTL_SECONDS
        payload: Dict[str, Any] = {
            "sub": user.user_id,
            "username": user.username,
            "role": user.role,
            "roles": roles,
            "permissions": permissions,
            "exp": expires_at,
        }
        payload_part = _b64_encode(
            json.dumps(payload, separators=(",", ":")).encode("utf-8")
        )
        signature = hmac.new(
            _secret(), payload_part.encode("ascii"), hashlib.sha256
        ).digest()
        return f"{payload_part}.{_b64_encode(signature)}", expires_at

    def verify_token(self, token: str) -> UserRequest:
        try:
            payload_part, signature_part = token.split(".", 1)
        except ValueError as exc:
            raise ValueError("Invalid token") from exc
        expected = hmac.new(
            _secret(), payload_part.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(_b64_encode(expected), signature_part):
            raise ValueError("Invalid token")
        payload = json.loads(_b64_decode(payload_part))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Token expired")
        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Invalid token")
        user = self._dao.get_by_user_id(user_id)
        if not user or not user.is_active:
            raise ValueError("User is inactive or does not exist")
        roles = self._dao.get_user_roles(user.user_id)
        permissions = self._dao.get_user_permissions(user.user_id)
        if user.is_superuser and "admin:access" not in permissions:
            self.ensure_rbac_defaults(user.user_id)
            roles = self._dao.get_user_roles(user.user_id)
            permissions = self._dao.get_user_permissions(user.user_id)
        return user_to_request(user, roles, permissions)

    def get_user_response(self, user_id: str) -> UserResponse:
        user = self._dao.get_by_user_id(user_id)
        if not user:
            raise ValueError("User not found")
        roles = self._dao.get_user_roles(user.user_id)
        permissions = self._dao.get_user_permissions(user.user_id)
        return user_to_response(user, roles, permissions)

    def list_users(
        self, keyword: Optional[str], page: int, page_size: int
    ) -> PaginationResult[UserResponse]:
        users, total = self._dao.list_users(keyword, page, page_size)
        items = [
            user_to_response(
                user,
                self._dao.get_user_roles(user.user_id),
                self._dao.get_user_permissions(user.user_id),
            )
            for user in users
        ]
        return PaginationResult(
            items=items,
            total_count=total,
            total_pages=(total + page_size - 1) // page_size if total else 0,
            page=page if total else 0,
            page_size=page_size,
        )

    def create_user(self, request: AdminUserCreateRequest) -> UserResponse:
        user_id = uuid.uuid4().hex
        role_codes = request.role_codes or ["viewer"]
        user = self._dao.create_user(
            user_id=user_id,
            username=request.username,
            password_hash=hash_password(request.password),
            role=role_codes[0] if role_codes else "viewer",
            nick_name=request.nick_name,
            real_name=request.real_name,
            email=request.email,
            avatar_url=request.avatar_url,
            is_superuser=request.is_superuser,
        )
        if request.is_active is False:
            user = self._dao.update_user(user.user_id, is_active=False) or user
        self._dao.set_user_roles(user.user_id, role_codes)
        return self.get_user_response(user.user_id)

    def update_user(
        self, user_id: str, request: AdminUserUpdateRequest
    ) -> UserResponse:
        kwargs = model_to_dict(request, exclude_unset=True, exclude={"role_codes"})
        role_codes = request.role_codes
        if role_codes:
            kwargs["role"] = role_codes[0]
        user = self._dao.update_user(user_id, **kwargs)
        if not user:
            raise ValueError("User not found")
        if role_codes is not None:
            self._dao.set_user_roles(user_id, role_codes)
        return self.get_user_response(user_id)

    def reset_password(self, user_id: str, password: str) -> None:
        user = self._dao.update_user(user_id, password_hash=hash_password(password))
        if not user:
            raise ValueError("User not found")

    def delete_user(self, user_id: str) -> None:
        if not self._dao.delete_user(user_id):
            raise ValueError("User not found or cannot delete")

    def list_roles(self) -> List[RoleResponse]:
        return [
            role_to_response(role, self._dao.get_role_permissions(role.role_code))
            for role in self._dao.list_roles()
        ]

    def create_role(self, request: RoleCreateRequest) -> RoleResponse:
        role = self._dao.create_role(
            request.role_code,
            request.role_name,
            request.description,
            is_builtin=False,
        )
        self._dao.set_role_permissions(role.role_code, request.permissions)
        return role_to_response(role, self._dao.get_role_permissions(role.role_code))

    def update_role(
        self, role_code: str, request: RoleUpdateRequest
    ) -> RoleResponse:
        role = self._dao.update_role(role_code, request.role_name, request.description)
        if not role:
            raise ValueError("Role not found")
        if request.permissions is not None:
            self._dao.set_role_permissions(role_code, request.permissions)
        return role_to_response(role, self._dao.get_role_permissions(role_code))

    def delete_role(self, role_code: str) -> None:
        if not self._dao.delete_role(role_code):
            raise ValueError("Role not found or builtin role cannot be deleted")

    def set_role_permissions(
        self, role_code: str, permission_codes: List[str]
    ) -> RoleResponse:
        role = self._dao.get_role(role_code)
        if not role:
            raise ValueError("Role not found")
        self._dao.set_role_permissions(role_code, permission_codes)
        return role_to_response(role, self._dao.get_role_permissions(role_code))

    def list_permissions(self) -> List[PermissionResponse]:
        return [
            permission_to_response(permission)
            for permission in self._dao.list_permissions()
        ]

    def add_audit_log(
        self,
        *,
        operator_user_id: Optional[str],
        action: str,
        resource: str,
        resource_id: Optional[str] = None,
        detail: Optional[Dict[str, Any]] = None,
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        self._dao.add_audit_log(
            operator_user_id=operator_user_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            detail=json.dumps(detail or {}, ensure_ascii=False),
            ip=ip,
            user_agent=user_agent,
        )

    def list_audit_logs(
        self, page: int, page_size: int
    ) -> PaginationResult[AuditLogResponse]:
        items, total = self._dao.list_audit_logs(page, page_size)
        return PaginationResult(
            items=[audit_to_response(item) for item in items],
            total_count=total,
            total_pages=(total + page_size - 1) // page_size if total else 0,
            page=page if total else 0,
            page_size=page_size,
        )


auth_service = AuthService()
