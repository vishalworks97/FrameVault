from typing import Optional
from fastapi import Header

from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token


def get_optional_token_user(authorization: Optional[str] = Header(default=None)) -> Optional[dict]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        return None
    if user_id <= 0:
        return None
    return {"userId": user_id, "username": str(payload.get("username", ""))}


def require_token_user(authorization: Optional[str] = Header(default=None)) -> dict:
    user = get_optional_token_user(authorization)
    if not user:
        raise UnauthorizedError("Authentication token required")
    return user
