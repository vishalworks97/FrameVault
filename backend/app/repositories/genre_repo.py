from typing import Any, List


class GenreRepository:
    def __init__(self, conn: Any):
        self.conn = conn

    def find_all(self) -> List[dict]:
        rows = self.conn.execute(
            "SELECT GenreID, GenreName FROM genres ORDER BY GenreName ASC"
        ).fetchall()
        return [{"genreId": r["GenreID"], "genreName": r["GenreName"]} for r in rows]

    def find_by_movie(self, movie_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT g.GenreID, g.GenreName
            FROM genres g
            INNER JOIN movie_genres mg ON g.GenreID = mg.GenreID
            WHERE mg.MovieID = ?
            ORDER BY g.GenreName ASC
            """,
            (movie_id,),
        ).fetchall()
        return [{"genreId": r["GenreID"], "genreName": r["GenreName"]} for r in rows]
