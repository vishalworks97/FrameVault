from typing import Any, List, Optional


def _escape_like(term: str) -> str:
    return term.replace("!", "!!").replace("%", "!%").replace("_", "!_")


class ActorRepository:
    def __init__(self, conn: Any):
        self.conn = conn

    def find_all(self, keyword: Optional[str] = None) -> List[dict]:
        if keyword and keyword.strip():
            rows = self.conn.execute(
                """
                SELECT a.ActorID, a.FullName, a.BirthDate, a.PhotoURL, COUNT(mc.MovieID) AS movie_count
                FROM actors a
                LEFT JOIN movie_cast mc ON a.ActorID = mc.ActorID
                WHERE LOWER(a.FullName) LIKE ? ESCAPE '!'
                GROUP BY a.ActorID, a.FullName, a.BirthDate, a.PhotoURL
                ORDER BY a.FullName ASC
                """,
                (f"%{_escape_like(keyword.strip().lower())}%",),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT a.ActorID, a.FullName, a.BirthDate, a.PhotoURL, COUNT(mc.MovieID) AS movie_count
                FROM actors a
                LEFT JOIN movie_cast mc ON a.ActorID = mc.ActorID
                GROUP BY a.ActorID, a.FullName, a.BirthDate, a.PhotoURL
                ORDER BY a.FullName ASC
                """
            ).fetchall()

        return [
            {
                "actorId": r["ActorID"],
                "fullName": r["FullName"],
                "birthDate": r["BirthDate"],
                "photoUrl": r["PhotoURL"],
                "movieCount": int(r["movie_count"]),
            }
            for r in rows
        ]

    def find_by_id(self, actor_id: int) -> Optional[dict]:
        r = self.conn.execute(
            """
            SELECT a.ActorID, a.FullName, a.BirthDate, a.PhotoURL, COUNT(mc.MovieID) AS movie_count
            FROM actors a
            LEFT JOIN movie_cast mc ON a.ActorID = mc.ActorID
            WHERE a.ActorID = ?
            GROUP BY a.ActorID, a.FullName, a.BirthDate, a.PhotoURL
            """,
            (actor_id,),
        ).fetchone()
        if not r:
            return None
        return {
            "actorId": r["ActorID"],
            "fullName": r["FullName"],
            "birthDate": r["BirthDate"],
            "photoUrl": r["PhotoURL"],
            "movieCount": int(r["movie_count"]),
        }

    def find_by_movie(self, movie_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT a.ActorID, a.FullName, a.BirthDate, a.PhotoURL
            FROM actors a
            INNER JOIN movie_cast mc ON a.ActorID = mc.ActorID
            WHERE mc.MovieID = ?
            ORDER BY a.FullName ASC
            """,
            (movie_id,),
        ).fetchall()
        return [
            {
                "actorId": r["ActorID"],
                "fullName": r["FullName"],
                "birthDate": r["BirthDate"],
                "photoUrl": r["PhotoURL"],
            }
            for r in rows
        ]
