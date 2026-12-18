from datetime import date
from typing import List, Optional

from app.core.exceptions import ConflictError
from app.db.database import INTEGRITY_ERRORS


class ReviewRepository:
    def __init__(self, conn):
        self.conn = conn

    def find_by_movie(self, movie_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT r.ReviewID, r.UserID, r.MovieID, u.Username, r.Rating, r.ReviewText, r.ReviewDate
            FROM reviews r
            INNER JOIN users u ON r.UserID = u.UserID
            WHERE r.MovieID = ?
            ORDER BY r.ReviewDate DESC, r.ReviewID DESC
            """,
            (movie_id,),
        ).fetchall()
        return [
            {
                "reviewId": r["ReviewID"],
                "userId": r["UserID"],
                "movieId": r["MovieID"],
                "username": r["Username"],
                "rating": round(float(r["Rating"]), 1),
                "comment": r["ReviewText"] or "",
                "reviewDate": r["ReviewDate"],
            }
            for r in rows
        ]

    def find_by_id(self, review_id: int) -> Optional[dict]:
        r = self.conn.execute(
            """
            SELECT r.ReviewID, r.UserID, r.MovieID, u.Username, r.Rating, r.ReviewText, r.ReviewDate
            FROM reviews r
            INNER JOIN users u ON r.UserID = u.UserID
            WHERE r.ReviewID = ?
            """,
            (review_id,),
        ).fetchone()
        if not r:
            return None
        return {
            "reviewId": r["ReviewID"],
            "userId": r["UserID"],
            "movieId": r["MovieID"],
            "username": r["Username"],
            "rating": round(float(r["Rating"]), 1),
            "comment": r["ReviewText"] or "",
            "reviewDate": r["ReviewDate"],
        }

    def has_user_reviewed(self, user_id: int, movie_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM reviews WHERE UserID = ? AND MovieID = ?",
            (user_id, movie_id),
        ).fetchone()
        return row is not None

    def add_review(self, user_id: int, movie_id: int, rating: float, comment: str) -> dict:
        today_str = date.today().isoformat()
        try:
            review_id = self.conn.insert_returning_id(
                """
                INSERT INTO reviews (UserID, MovieID, Rating, ReviewText, ReviewDate)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, movie_id, round(float(rating), 1), comment.strip(), today_str),
                "ReviewID",
            )
        except INTEGRITY_ERRORS as exc:
            raise ConflictError("You have already reviewed this movie") from exc
        return self.find_by_id(review_id)

    def update_review(self, review_id: int, rating: float, comment: str) -> Optional[dict]:
        today_str = date.today().isoformat()
        self.conn.execute(
            """
            UPDATE reviews
            SET Rating = ?, ReviewText = ?, ReviewDate = ?
            WHERE ReviewID = ?
            """,
            (round(float(rating), 1), comment.strip(), today_str, review_id),
        )
        return self.find_by_id(review_id)

    def delete_review(self, review_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM reviews WHERE ReviewID = ?", (review_id,))
        return cur.rowcount > 0
