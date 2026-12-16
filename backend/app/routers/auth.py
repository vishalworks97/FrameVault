from fastapi import APIRouter, Depends

from app.core.exceptions import NotFoundError
from app.core.rate_limit import enforce_auth_rate_limit
from app.db.database import get_db
from app.repositories.user_repo import UserRepository
from app.routers.deps import require_token_user
from app.schemas.dto import AuthRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=201,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def signup(payload: AuthRequest):
    with get_db() as conn:
        return AuthService(conn).signup(payload.username, payload.password)


@router.post(
    "/login",
    response_model=UserResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def login(payload: AuthRequest):
    with get_db() as conn:
        return AuthService(conn).login(payload.username, payload.password)


@router.get("/me", response_model=UserResponse)
def me(current_user: dict = Depends(require_token_user)):
    with get_db() as conn:
        user = UserRepository(conn).find_by_id(current_user["userId"])
        if not user:
            raise NotFoundError("User not found")
        return {
            "userId": user["userId"],
            "username": user["username"],
            "joinDate": user["joinDate"],
        }
