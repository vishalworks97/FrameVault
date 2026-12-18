from typing import List
from fastapi import APIRouter, Depends, Path, Query

from app.core.exceptions import ForbiddenError
from app.db.database import get_db
from app.routers.deps import require_token_user
from app.schemas.dto import ReviewCreateRequest, ReviewDTO, ReviewUpdateRequest
from app.services.review_service import ReviewService

router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


@router.get("", response_model=List[ReviewDTO])
def get_reviews(movieId: int = Query(..., gt=0)):
    with get_db() as conn:
        return ReviewService(conn).get_reviews_for_movie(movieId)


@router.post("", response_model=ReviewDTO, status_code=201)
def create_review(
    payload: ReviewCreateRequest,
    current_user: dict = Depends(require_token_user),
):
    if payload.userId is not None and payload.userId != current_user["userId"]:
        raise ForbiddenError("Cannot submit review on behalf of another user")
    with get_db() as conn:
        return ReviewService(conn).add_review(
            user_id=current_user["userId"],
            movie_id=payload.movieId,
            rating=payload.rating,
            comment=payload.comment,
        )


@router.put("/{review_id}", response_model=ReviewDTO)
def update_review(
    payload: ReviewUpdateRequest,
    review_id: int = Path(..., gt=0),
    current_user: dict = Depends(require_token_user),
):
    with get_db() as conn:
        return ReviewService(conn).update_review(
            review_id=review_id,
            user_id=current_user["userId"],
            rating=payload.rating,
            comment=payload.comment,
        )


@router.delete("/{review_id}")
def delete_review(
    review_id: int = Path(..., gt=0),
    current_user: dict = Depends(require_token_user),
):
    with get_db() as conn:
        ReviewService(conn).delete_review(review_id=review_id, user_id=current_user["userId"])
        return {"success": True}
