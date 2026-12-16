from typing import List

from app.repositories.movie_repo import MovieRepository


class WatchlistRepository:
    def __init__(self, conn):
        self.conn = conn
        self.movie_repo = MovieRepository(conn)

    def exists(self, user_id: int, movie_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM watchlist WHERE UserID = ? AND MovieID = ?",
            (user_id, movie_id),
        ).fetchone()
        return row is not None

    def add(self, user_id: int, movie_id: int) -> None:
        self.conn.insert_ignore("watchlist", ("UserID", "MovieID"), (user_id, movie_id))

    def remove(self, user_id: int, movie_id: int) -> bool:
        cur = self.conn.execute(
            "DELETE FROM watchlist WHERE UserID = ? AND MovieID = ?",
            (user_id, movie_id),
        )
        return cur.rowcount > 0

    def get_user_watchlist(self, user_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT m.MovieID, m.Title, m.ReleaseYear, m.Runtime, m.Description, m.PosterURL, m.ContentRating
            FROM movies m
            INNER JOIN watchlist w ON m.MovieID = w.MovieID
            WHERE w.UserID = ?
            ORDER BY w.WatchlistID DESC
            """,
            (user_id,),
        ).fetchall()
        return self.movie_repo._enrich_movies(rows)
