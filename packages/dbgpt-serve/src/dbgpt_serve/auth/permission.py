"""Permission dependencies for authenticated APIs."""

from typing import Callable

from fastapi import Depends, HTTPException

from dbgpt_serve.utils.auth import UserRequest, get_user_from_headers


def has_permission(user: UserRequest, permission_code: str) -> bool:
    """Return whether a user has a permission code."""
    if user.is_superuser:
        return True
    if permission_code in (user.permissions or []):
        return True
    return False


def require_permission(permission_code: str) -> Callable:
    """FastAPI dependency that requires a permission code."""

    def _dependency(user: UserRequest = Depends(get_user_from_headers)) -> UserRequest:
        if not has_permission(user, permission_code):
            raise HTTPException(status_code=403, detail="Permission denied")
        return user

    return _dependency

