"""User metadata models for local username/password authentication."""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, UniqueConstraint

from dbgpt.storage.metadata import BaseDao, Model


class AuthUserEntity(Model):
    """Local user account."""

    __tablename__ = "dbgpt_user"
    __table_args__ = (
        UniqueConstraint("username", name="uk_dbgpt_user_username"),
        UniqueConstraint("user_id", name="uk_dbgpt_user_user_id"),
    )

    id = Column(Integer, primary_key=True, comment="Auto increment id")
    user_id = Column(String(64), nullable=False, index=True, comment="User id")
    username = Column(String(128), nullable=False, index=True, comment="Login name")
    password_hash = Column(String(256), nullable=False, comment="Password hash")
    role = Column(String(32), nullable=False, default="normal", comment="User role")
    nick_name = Column(String(128), nullable=True, comment="Display name")
    real_name = Column(String(128), nullable=True, comment="Real name")
    email = Column(String(255), nullable=True, comment="Email")
    avatar_url = Column(String(512), nullable=True, comment="Avatar url")
    is_active = Column(Boolean, default=True, nullable=False, comment="Active user")
    is_superuser = Column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
        comment="Super administrator",
    )
    gmt_created = Column(DateTime, default=datetime.utcnow, comment="Creation time")
    gmt_modified = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        comment="Modification time",
    )


class AuthRoleEntity(Model):
    """RBAC role."""

    __tablename__ = "dbgpt_role"
    __table_args__ = (UniqueConstraint("role_code", name="uk_dbgpt_role_code"),)

    id = Column(Integer, primary_key=True, comment="Auto increment id")
    role_code = Column(String(64), nullable=False, index=True, comment="Role code")
    role_name = Column(String(128), nullable=False, comment="Role name")
    description = Column(String(512), nullable=True, comment="Description")
    is_builtin = Column(
        Boolean, default=False, server_default="0", nullable=False, comment="Builtin role"
    )
    gmt_created = Column(DateTime, default=datetime.utcnow, comment="Creation time")
    gmt_modified = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        comment="Modification time",
    )


class AuthPermissionEntity(Model):
    """RBAC permission."""

    __tablename__ = "dbgpt_permission"
    __table_args__ = (
        UniqueConstraint("permission_code", name="uk_dbgpt_permission_code"),
    )

    id = Column(Integer, primary_key=True, comment="Auto increment id")
    permission_code = Column(
        String(128), nullable=False, index=True, comment="Permission code"
    )
    permission_name = Column(String(128), nullable=False, comment="Permission name")
    resource = Column(String(64), nullable=False, comment="Resource")
    action = Column(String(64), nullable=False, comment="Action")
    description = Column(String(512), nullable=True, comment="Description")
    is_builtin = Column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
        comment="Builtin permission",
    )
    gmt_created = Column(DateTime, default=datetime.utcnow, comment="Creation time")
    gmt_modified = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        comment="Modification time",
    )


class AuthUserRoleEntity(Model):
    """User-role relation."""

    __tablename__ = "dbgpt_user_role"
    __table_args__ = (
        UniqueConstraint("user_id", "role_code", name="uk_dbgpt_user_role"),
    )

    id = Column(Integer, primary_key=True, comment="Auto increment id")
    user_id = Column(String(64), nullable=False, index=True, comment="User id")
    role_code = Column(String(64), nullable=False, index=True, comment="Role code")
    gmt_created = Column(DateTime, default=datetime.utcnow, comment="Creation time")


class AuthRolePermissionEntity(Model):
    """Role-permission relation."""

    __tablename__ = "dbgpt_role_permission"
    __table_args__ = (
        UniqueConstraint(
            "role_code", "permission_code", name="uk_dbgpt_role_permission"
        ),
    )

    id = Column(Integer, primary_key=True, comment="Auto increment id")
    role_code = Column(String(64), nullable=False, index=True, comment="Role code")
    permission_code = Column(
        String(128), nullable=False, index=True, comment="Permission code"
    )
    gmt_created = Column(DateTime, default=datetime.utcnow, comment="Creation time")


class AuthAuditLogEntity(Model):
    """Authentication and administration audit log."""

    __tablename__ = "dbgpt_audit_log"

    id = Column(Integer, primary_key=True, comment="Auto increment id")
    operator_user_id = Column(
        String(64), nullable=True, index=True, comment="Operator user id"
    )
    action = Column(String(128), nullable=False, index=True, comment="Action")
    resource = Column(String(128), nullable=False, index=True, comment="Resource")
    resource_id = Column(String(128), nullable=True, comment="Resource id")
    detail = Column(Text, nullable=True, comment="Detail")
    ip = Column(String(64), nullable=True, comment="Client ip")
    user_agent = Column(String(512), nullable=True, comment="User agent")
    gmt_created = Column(DateTime, default=datetime.utcnow, comment="Creation time")


class AuthUserDao(BaseDao[AuthUserEntity, AuthUserEntity, AuthUserEntity]):
    """DAO for local users."""

    def get_by_username(self, username: str) -> Optional[AuthUserEntity]:
        with self.session(commit=False) as session:
            return (
                session.query(AuthUserEntity)
                .filter(AuthUserEntity.username == username)
                .first()
            )

    def get_by_user_id(self, user_id: str) -> Optional[AuthUserEntity]:
        with self.session(commit=False) as session:
            return (
                session.query(AuthUserEntity)
                .filter(AuthUserEntity.user_id == user_id)
                .first()
            )

    def list_users(
        self, keyword: Optional[str] = None, page: int = 1, page_size: int = 20
    ) -> tuple[List[AuthUserEntity], int]:
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 20
        with self.session(commit=False) as session:
            query = session.query(AuthUserEntity)
            if keyword:
                keyword_like = f"%{keyword}%"
                query = query.filter(
                    AuthUserEntity.username.like(keyword_like)
                    | AuthUserEntity.user_id.like(keyword_like)
                    | AuthUserEntity.nick_name.like(keyword_like)
                    | AuthUserEntity.email.like(keyword_like)
                )
            total = query.order_by(None).count()
            items = (
                query.order_by(AuthUserEntity.id.desc())
                .limit(page_size)
                .offset((page - 1) * page_size)
                .all()
            )
            return [self._copy_user(item) for item in items], total

    def create_user(
        self,
        *,
        user_id: str,
        username: str,
        password_hash: str,
        role: str = "normal",
        nick_name: Optional[str] = None,
        real_name: Optional[str] = None,
        email: Optional[str] = None,
        avatar_url: Optional[str] = None,
        is_superuser: bool = False,
    ) -> AuthUserEntity:
        with self.session() as session:
            entity = AuthUserEntity(
                user_id=user_id,
                username=username,
                password_hash=password_hash,
                role=role,
                nick_name=nick_name or username,
                real_name=real_name or nick_name or username,
                email=email,
                avatar_url=avatar_url,
                is_active=True,
                is_superuser=is_superuser,
            )
            session.add(entity)
            session.flush()
            session.refresh(entity)
            return self._copy_user(entity)

    def update_user(self, user_id: str, **kwargs) -> Optional[AuthUserEntity]:
        allowed_fields = {
            "username",
            "role",
            "nick_name",
            "real_name",
            "email",
            "avatar_url",
            "is_active",
            "is_superuser",
            "password_hash",
        }
        with self.session() as session:
            entity = (
                session.query(AuthUserEntity)
                .filter(AuthUserEntity.user_id == user_id)
                .first()
            )
            if not entity:
                return None
            for key, value in kwargs.items():
                if key in allowed_fields and value is not None:
                    setattr(entity, key, value)
            session.flush()
            session.refresh(entity)
            return self._copy_user(entity)

    def delete_user(self, user_id: str) -> bool:
        with self.session() as session:
            entity = (
                session.query(AuthUserEntity)
                .filter(AuthUserEntity.user_id == user_id)
                .first()
            )
            if not entity:
                return False
            session.query(AuthUserRoleEntity).filter(
                AuthUserRoleEntity.user_id == user_id
            ).delete()
            session.delete(entity)
            return True

    def list_roles(self) -> List[AuthRoleEntity]:
        with self.session(commit=False) as session:
            items = session.query(AuthRoleEntity).order_by(AuthRoleEntity.id.asc()).all()
            return [self._copy_role(item) for item in items]

    def get_role(self, role_code: str) -> Optional[AuthRoleEntity]:
        with self.session(commit=False) as session:
            entity = (
                session.query(AuthRoleEntity)
                .filter(AuthRoleEntity.role_code == role_code)
                .first()
            )
            return self._copy_role(entity) if entity else None

    def create_role(
        self,
        role_code: str,
        role_name: str,
        description: Optional[str] = None,
        is_builtin: bool = False,
    ) -> AuthRoleEntity:
        with self.session() as session:
            entity = AuthRoleEntity(
                role_code=role_code,
                role_name=role_name,
                description=description,
                is_builtin=is_builtin,
            )
            session.add(entity)
            session.flush()
            session.refresh(entity)
            return self._copy_role(entity)

    def update_role(
        self,
        role_code: str,
        role_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Optional[AuthRoleEntity]:
        with self.session() as session:
            entity = (
                session.query(AuthRoleEntity)
                .filter(AuthRoleEntity.role_code == role_code)
                .first()
            )
            if not entity:
                return None
            if role_name is not None:
                entity.role_name = role_name
            if description is not None:
                entity.description = description
            session.flush()
            session.refresh(entity)
            return self._copy_role(entity)

    def delete_role(self, role_code: str) -> bool:
        with self.session() as session:
            entity = (
                session.query(AuthRoleEntity)
                .filter(AuthRoleEntity.role_code == role_code)
                .first()
            )
            if not entity or entity.is_builtin:
                return False
            session.query(AuthUserRoleEntity).filter(
                AuthUserRoleEntity.role_code == role_code
            ).delete()
            session.query(AuthRolePermissionEntity).filter(
                AuthRolePermissionEntity.role_code == role_code
            ).delete()
            session.delete(entity)
            return True

    def list_permissions(self) -> List[AuthPermissionEntity]:
        with self.session(commit=False) as session:
            items = (
                session.query(AuthPermissionEntity)
                .order_by(AuthPermissionEntity.resource.asc())
                .all()
            )
            return [self._copy_permission(item) for item in items]

    def ensure_permission(
        self,
        permission_code: str,
        permission_name: str,
        resource: str,
        action: str,
        description: Optional[str] = None,
    ) -> None:
        with self.session() as session:
            exists = (
                session.query(AuthPermissionEntity)
                .filter(AuthPermissionEntity.permission_code == permission_code)
                .first()
            )
            if exists:
                return
            session.add(
                AuthPermissionEntity(
                    permission_code=permission_code,
                    permission_name=permission_name,
                    resource=resource,
                    action=action,
                    description=description,
                    is_builtin=True,
                )
            )

    def ensure_role(
        self,
        role_code: str,
        role_name: str,
        description: Optional[str] = None,
        is_builtin: bool = True,
    ) -> None:
        with self.session() as session:
            exists = (
                session.query(AuthRoleEntity)
                .filter(AuthRoleEntity.role_code == role_code)
                .first()
            )
            if exists:
                return
            session.add(
                AuthRoleEntity(
                    role_code=role_code,
                    role_name=role_name,
                    description=description,
                    is_builtin=is_builtin,
                )
            )

    def set_user_roles(self, user_id: str, role_codes: List[str]) -> None:
        with self.session() as session:
            session.query(AuthUserRoleEntity).filter(
                AuthUserRoleEntity.user_id == user_id
            ).delete()
            for role_code in sorted(set(role_codes)):
                session.add(AuthUserRoleEntity(user_id=user_id, role_code=role_code))

    def get_user_roles(self, user_id: str) -> List[str]:
        with self.session(commit=False) as session:
            rows = (
                session.query(AuthUserRoleEntity.role_code)
                .filter(AuthUserRoleEntity.user_id == user_id)
                .all()
            )
            return [row[0] for row in rows]

    def set_role_permissions(self, role_code: str, permission_codes: List[str]) -> None:
        with self.session() as session:
            session.query(AuthRolePermissionEntity).filter(
                AuthRolePermissionEntity.role_code == role_code
            ).delete()
            for permission_code in sorted(set(permission_codes)):
                session.add(
                    AuthRolePermissionEntity(
                        role_code=role_code, permission_code=permission_code
                    )
                )

    def get_role_permissions(self, role_code: str) -> List[str]:
        with self.session(commit=False) as session:
            rows = (
                session.query(AuthRolePermissionEntity.permission_code)
                .filter(AuthRolePermissionEntity.role_code == role_code)
                .all()
            )
            return [row[0] for row in rows]

    def get_user_permissions(self, user_id: str) -> List[str]:
        roles = self.get_user_roles(user_id)
        if not roles:
            return []
        with self.session(commit=False) as session:
            rows = (
                session.query(AuthRolePermissionEntity.permission_code)
                .filter(AuthRolePermissionEntity.role_code.in_(roles))
                .distinct()
                .all()
            )
            return [row[0] for row in rows]

    def add_audit_log(
        self,
        *,
        operator_user_id: Optional[str],
        action: str,
        resource: str,
        resource_id: Optional[str] = None,
        detail: Optional[str] = None,
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        with self.session() as session:
            session.add(
                AuthAuditLogEntity(
                    operator_user_id=operator_user_id,
                    action=action,
                    resource=resource,
                    resource_id=resource_id,
                    detail=detail,
                    ip=ip,
                    user_agent=user_agent,
                )
            )

    def list_audit_logs(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[List[AuthAuditLogEntity], int]:
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 20
        with self.session(commit=False) as session:
            query = session.query(AuthAuditLogEntity)
            total = query.order_by(None).count()
            items = (
                query.order_by(AuthAuditLogEntity.id.desc())
                .limit(page_size)
                .offset((page - 1) * page_size)
                .all()
            )
            return [self._copy_audit(item) for item in items], total

    @staticmethod
    def _copy_user(entity: AuthUserEntity) -> AuthUserEntity:
        return AuthUserEntity(
            id=entity.id,
            user_id=entity.user_id,
            username=entity.username,
            password_hash=entity.password_hash,
            role=entity.role,
            nick_name=entity.nick_name,
            real_name=entity.real_name,
            email=entity.email,
            avatar_url=entity.avatar_url,
            is_active=entity.is_active,
            is_superuser=entity.is_superuser,
            gmt_created=entity.gmt_created,
            gmt_modified=entity.gmt_modified,
        )

    @staticmethod
    def _copy_role(entity: AuthRoleEntity) -> AuthRoleEntity:
        return AuthRoleEntity(
            id=entity.id,
            role_code=entity.role_code,
            role_name=entity.role_name,
            description=entity.description,
            is_builtin=entity.is_builtin,
            gmt_created=entity.gmt_created,
            gmt_modified=entity.gmt_modified,
        )

    @staticmethod
    def _copy_permission(entity: AuthPermissionEntity) -> AuthPermissionEntity:
        return AuthPermissionEntity(
            id=entity.id,
            permission_code=entity.permission_code,
            permission_name=entity.permission_name,
            resource=entity.resource,
            action=entity.action,
            description=entity.description,
            is_builtin=entity.is_builtin,
            gmt_created=entity.gmt_created,
            gmt_modified=entity.gmt_modified,
        )

    @staticmethod
    def _copy_audit(entity: AuthAuditLogEntity) -> AuthAuditLogEntity:
        return AuthAuditLogEntity(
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
