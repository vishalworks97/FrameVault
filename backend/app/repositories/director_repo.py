from typing import Any, List, Optional


def _escape_like(term: str) -> str:
    return term.replace("!", "!!").replace("%", "!%").replace("_", "!_")


class DirectorRepository:
    def __init__(self, conn: Any):
        self.conn = conn

    def find_all(self, keyword: Optional[str] = None) -> List[dict]:
        if keyword and keyword.strip():
            rows = self.conn.execute(
                """
                SELECT d.DirectorID, d.FullName, d.BirthDate, COUNT(md.MovieID) AS movie_count
                FROM directors d
                LEFT JOIN movie_directors md ON d.DirectorID = md.DirectorID
                WHERE LOWER(d.FullName) LIKE ? ESCAPE '!'
                GROUP BY d.DirectorID, d.FullName, d.BirthDate
                ORDER BY d.FullName ASC
                """,
                (f"%{_escape_like(keyword.strip().lower())}%",),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT d.DirectorID, d.FullName, d.BirthDate, COUNT(md.MovieID) AS movie_count
                FROM directors d
                LEFT JOIN movie_directors md ON d.DirectorID = md.DirectorID
                GROUP BY d.DirectorID, d.FullName, d.BirthDate
                ORDER BY d.FullName ASC
                """
            ).fetchall()

        return [
            {
                "directorId": r["DirectorID"],
                "fullName": r["FullName"],
                "birthDate": r["BirthDate"],
                "movieCount": int(r["movie_count"]),
            }
            for r in rows
        ]

    def find_by_id(self, director_id: int) -> Optional[dict]:
        r = self.conn.execute(
            """
            SELECT d.DirectorID, d.FullName, d.BirthDate, COUNT(md.MovieID) AS movie_count
            FROM directors d
            LEFT JOIN movie_directors md ON d.DirectorID = md.DirectorID
            WHERE d.DirectorID = ?
            GROUP BY d.DirectorID, d.FullName, d.BirthDate
            """,
            (director_id,),
        ).fetchone()
        if not r:
            return None
        return {
            "directorId": r["DirectorID"],
            "fullName": r["FullName"],
            "birthDate": r["BirthDate"],
            "movieCount": int(r["movie_count"]),
        }

    def find_by_movie(self, movie_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT d.DirectorID, d.FullName, d.BirthDate
            FROM directors d
            INNER JOIN movie_directors md ON d.DirectorID = md.DirectorID
            WHERE md.MovieID = ?
            ORDER BY d.FullName ASC
            """,
            (movie_id,),
        ).fetchall()
        return [
            {
                "directorId": r["DirectorID"],
                "fullName": r["FullName"],
                "birthDate": r["BirthDate"],
            }
            for r in rows
        ]
