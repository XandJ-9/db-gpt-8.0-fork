import logging
import os
from typing import List, Optional

from fastapi import Header, HTTPException

from dbgpt._private.pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class UserRequest(BaseModel):
    user_id: Optional[str] = None
    user_no: Optional[str] = None
    real_name: Optional[str] = None
    # same with user_id
    user_name: Optional[str] = None
    user_channel: Optional[str] = None
    role: Optional[str] = "normal"
    nick_name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    nick_name_like: Optional[str] = None
    roles: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)
    is_superuser: bool = False


def get_user_from_headers(
    authorization: Optional[str] = Header(None),
    header_user_id: Optional[str] = Header(None, alias="user-id"),
):
    try:
        if authorization:
            scheme, _, token = authorization.partition(" ")
            if scheme.lower() != "bearer" or not token:
                raise HTTPException(status_code=401, detail="Invalid authorization")
            from dbgpt_serve.auth.service import auth_service

            return auth_service.verify_token(token)

        # Compatibility escape hatch for legacy development scripts.
        if header_user_id and os.getenv("DBGPT_AUTH_ALLOW_USER_ID_HEADER") == "true":
            return UserRequest(
                user_id=header_user_id,
                role="admin",
                nick_name=header_user_id,
                real_name=header_user_id,
            )
        raise HTTPException(status_code=401, detail="Authentication required")
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("Authentication failed!")
        raise HTTPException(status_code=401, detail=f"Authentication failed. {str(e)}")
