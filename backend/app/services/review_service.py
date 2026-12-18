from typing import Any, List

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.repositories.movie_repo import MovieRepository
from app.repositories.review_repo import ReviewRepository
from app.repositories.user_repo import UserRepository


class ReviewService:
    def __init__(self, conn: Any):
        self.review_repo = ReviewRepository(conn)
        self.movie_repo = MovieRepository(conn)
        self.user_repo = UserRepository(conn)

    def get_reviews_for_movie(self, movie_id: int) -> List[dict]:
        if not self.movie_repo.find_by_id(movie_id):
            raise NotFoundError(f"Movie {movie_id} not found")
        return self.review_repo.find_by_movie(movie_id)

    def add_review(self, user_id: int, movie_id: int, rating: float, comment: str) -> dict:
        if not self.user_repo.find_by_id(user_id):
            raise NotFoundError(f"User {user_id} not found")
        if not self.movie_repo.find_by_id(movie_id):
            raise NotFoundError(f"Movie {movie_id} not found")
        if rating < 1.0 or rating > 10.0:
            raise ValidationError("Rating must be between 1.0 and 10.0")
        if not comment or not comment.strip():
            raise ValidationError("Review comment cannot be empty")
        if self.review_repo.has_user_reviewed(user_id, movie_id):
            raise ConflictError("You have already reviewed this movie")

        return self.review_repo.add_review(user_id, movie_id, rating, comment)

    def update_review(self, review_id: int, user_id: int, rating: float, comment: str) -> dict:
        existing = self.review_repo.find_by_id(review_id)
        if not existing:
            raise NotFoundError(f"Review {review_id} not found")
        if existing["userId"] != user_id:
            raise ForbiddenError("You can only edit your own review")
        if rating < 1.0 or rating > 10.0:
            raise ValidationError("Rating must be between 1.0 and 10.0")
        if not comment or not comment.strip():
            raise ValidationError("Review comment cannot be empty")
        return self.review_repo.update_review(review_id, rating, comment)

    def delete_review(self, review_id: int, user_id: int) -> None:
        existing = self.review_repo.find_by_id(review_id)
        if not existing:
            raise NotFoundError(f"Review {review_id} not found")
        if existing["userId"] != user_id:
            raise ForbiddenError("You can only delete your own review")
        self.review_repo.delete_review(review_id)
