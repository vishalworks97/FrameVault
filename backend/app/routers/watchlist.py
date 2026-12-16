from typing import List, Optional
from fastapi import APIRouter, Depends, Query

from app.core.exceptions import ForbiddenError
from app.db.database import get_db
from app.routers.deps import require_token_user
from app.schemas.dto import WatchlistItemDTO, WatchlistRequest
from app.services.watchlist_service import WatchlistService

router = APIRouter(prefix="/api/watchlist", tags=["Watchlist"])


def _resolve_authorized_user_id(requested_user_id: Optional[int], current_user: dict) -> int:
    auth_user_id = current_user["userId"]
    if requested_user_id is not None and requested_user_id != auth_user_id:
        raise ForbiddenError("Cannot access or modify another user's watchlist")
    return auth_user_id


@router.get("", response_model=List[WatchlistItemDTO])
def get_watchlist(
    userId: Optional[int] = Query(default=None, gt=0),
    current_user: dict = Depends(require_token_user),
):
    target_user_id = _resolve_authorized_user_id(userId, current_user)
    with get_db() as conn:
        return WatchlistService(conn).get_user_watchlist(target_user_id)


@router.get("/check")
def check_watchlist(
    movieId: int = Query(..., gt=0),
    userId: Optional[int] = Query(default=None, gt=0),
    current_user: dict = Depends(require_token_user),
):
    target_user_id = _resolve_authorized_user_id(userId, current_user)
    with get_db() as conn:
        return {"inWatchlist": WatchlistService(conn).is_in_watchlist(target_user_id, movieId)}


@router.post("")
def update_watchlist(
    payload: WatchlistRequest,
    current_user: dict = Depends(require_token_user),
):
    target_user_id = _resolve_authorized_user_id(payload.userId, current_user)
    with get_db() as conn:
        return WatchlistService(conn).modify_watchlist(
            user_id=target_user_id,
            movie_id=payload.movieId,
            action=payload.action,
        )
