from typing import Any, Dict, List, Optional


def _escape_like(term: str) -> str:
    return term.replace("!", "!!").replace("%", "!%").replace("_", "!_")


class MovieRepository:
    def __init__(self, conn: Any):
        self.conn = conn

    def _enrich_movies(self, rows: List[Any]) -> List[dict]:
        if not rows:
            return []
        movie_ids = [r["MovieID"] for r in rows]
        placeholders = ",".join("?" * len(movie_ids))

        # Fetch average ratings and review counts in one query
        stats_rows = self.conn.execute(
            f"""
            SELECT MovieID, COALESCE(AVG(Rating), 0.0) AS avg_rating, COUNT(*) AS rev_count
            FROM reviews
            WHERE MovieID IN ({placeholders})
            GROUP BY MovieID
            """,
            movie_ids,
        ).fetchall()
        stats_map: Dict[int, tuple] = {
            r["MovieID"]: (round(float(r["avg_rating"]), 1), int(r["rev_count"]))
            for r in stats_rows
        }

        # Fetch genres per movie in one query
        genre_rows = self.conn.execute(
            f"""
            SELECT mg.MovieID, g.GenreName
            FROM movie_genres mg
            INNER JOIN genres g ON g.GenreID = mg.GenreID
            WHERE mg.MovieID IN ({placeholders})
            ORDER BY g.GenreName
            """,
            movie_ids,
        ).fetchall()
        genre_map: Dict[int, List[str]] = {}
        for gr in genre_rows:
            genre_map.setdefault(gr["MovieID"], []).append(gr["GenreName"])

        results = []
        for r in rows:
            m_id = r["MovieID"]
            avg_rating, rev_count = stats_map.get(m_id, (0.0, 0))
            results.append(
                {
                    "movieId": m_id,
                    "title": r["Title"],
                    "releaseYear": r["ReleaseYear"],
                    "runtime": r["Runtime"],
                    "contentRating": r["ContentRating"],
                    "description": r["Description"],
                    "posterUrl": r["PosterURL"],
                    "averageRating": avg_rating,
                    "reviewCount": rev_count,
                    "genres": genre_map.get(m_id, []),
                }
            )
        return results

    def find_by_id(self, movie_id: int) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT MovieID, Title, ReleaseYear, Runtime, Description, PosterURL, ContentRating FROM movies WHERE MovieID = ?",
            (movie_id,),
        ).fetchone()
        if not row:
            return None
        return self._enrich_movies([row])[0]

    def search_and_filter(
        self,
        keyword: Optional[str] = None,
        year: Optional[int] = None,
        genre_id: Optional[int] = None,
        director_id: Optional[int] = None,
        sort: str = "title",
    ) -> List[dict]:
        clauses = []
        params: List[object] = []
        joins = []

        if genre_id is not None:
            joins.append("INNER JOIN movie_genres mg ON m.MovieID = mg.MovieID")
            clauses.append("mg.GenreID = ?")
            params.append(genre_id)

        if director_id is not None:
            joins.append("INNER JOIN movie_directors md ON m.MovieID = md.MovieID")
            clauses.append("md.DirectorID = ?")
            params.append(director_id)

        if keyword and keyword.strip():
            clauses.append("LOWER(m.Title) LIKE ? ESCAPE '!'")
            params.append(f"%{_escape_like(keyword.strip().lower())}%")

        if year is not None:
            clauses.append("m.ReleaseYear = ?")
            params.append(year)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        join_sql = " ".join(joins)

        sql = f"""
            SELECT DISTINCT m.MovieID, m.Title, m.ReleaseYear, m.Runtime, m.Description, m.PosterURL, m.ContentRating
            FROM movies m
            {join_sql}
            {where_sql}
        """
        rows = self.conn.execute(sql, params).fetchall()
        movies = self._enrich_movies(rows)

        if sort == "rating":
            movies.sort(key=lambda m: (-m["averageRating"], -m["reviewCount"], m["title"]))
        elif sort == "year_desc":
            movies.sort(key=lambda m: (-m["releaseYear"], -m["averageRating"], m["title"]))
        elif sort == "year_asc":
            movies.sort(key=lambda m: (m["releaseYear"], m["title"]))
        else:
            movies.sort(key=lambda m: m["title"].lower())

        return movies

    def find_by_actor(self, actor_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT DISTINCT m.MovieID, m.Title, m.ReleaseYear, m.Runtime, m.Description, m.PosterURL, m.ContentRating
            FROM movies m
            INNER JOIN movie_cast mc ON m.MovieID = mc.MovieID
            WHERE mc.ActorID = ?
            ORDER BY m.ReleaseYear DESC
            """,
            (actor_id,),
        ).fetchall()
        return self._enrich_movies(rows)

    def find_by_director(self, director_id: int) -> List[dict]:
        rows = self.conn.execute(
            """
            SELECT DISTINCT m.MovieID, m.Title, m.ReleaseYear, m.Runtime, m.Description, m.PosterURL, m.ContentRating
            FROM movies m
            INNER JOIN movie_directors md ON m.MovieID = md.MovieID
            WHERE md.DirectorID = ?
            ORDER BY m.ReleaseYear DESC
            """,
            (director_id,),
        ).fetchall()
        return self._enrich_movies(rows)

    def get_available_years(self) -> List[int]:
        rows = self.conn.execute(
            "SELECT DISTINCT ReleaseYear FROM movies ORDER BY ReleaseYear DESC"
        ).fetchall()
        return [int(r["ReleaseYear"]) for r in rows]
