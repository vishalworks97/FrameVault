from typing import Any, List

from app.core.exceptions import NotFoundError, ValidationError
from app.repositories.movie_repo import MovieRepository
from app.repositories.user_repo import UserRepository
from app.repositories.watchlist_repo import WatchlistRepository


class WatchlistService:
    def __init__(self, conn: Any):
        self.watchlist_repo = WatchlistRepository(conn)
        self.user_repo = UserRepository(conn)
        self.movie_repo = MovieRepository(conn)

    def get_user_watchlist(self, user_id: int) -> List[dict]:
        if not self.user_repo.find_by_id(user_id):
            raise NotFoundError(f"User {user_id} not found")
        return self.watchlist_repo.get_user_watchlist(user_id)

    def modify_watchlist(self, user_id: int, movie_id: int, action: str) -> dict:
        if not self.user_repo.find_by_id(user_id):
            raise NotFoundError(f"User {user_id} not found")
        if not self.movie_repo.find_by_id(movie_id):
            raise NotFoundError(f"Movie {movie_id} not found")

        if action == "add":
            self.watchlist_repo.add(user_id, movie_id)
            return {"success": True, "inWatchlist": True}
        elif action == "remove":
            self.watchlist_repo.remove(user_id, movie_id)
            return {"success": True, "inWatchlist": False}
        else:
            raise ValidationError("Action must be 'add' or 'remove'")

    def is_in_watchlist(self, user_id: int, movie_id: int) -> bool:
        return self.watchlist_repo.exists(user_id, movie_id)
