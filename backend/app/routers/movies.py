from typing import List, Literal, Optional
from fastapi import APIRouter, Path, Query

from app.core.exceptions import NotFoundError
from app.db.database import REVIEW_INSIGHTS_SQL, WATCHLIST_INSIGHTS_SQL, get_db
from app.schemas.dto import MovieDetailsDTO, MovieSummaryDTO
from app.services.movie_service import MovieService

router = APIRouter(prefix="/api/movies", tags=["Movies"])


@router.get("", response_model=List[MovieSummaryDTO])
def list_movies(
    keyword: Optional[str] = Query(default=None, max_length=100),
    year: Optional[int] = Query(default=None, ge=1888, le=2100),
    genreId: Optional[int] = Query(default=None, gt=0),
    directorId: Optional[int] = Query(default=None, gt=0),
    sort: Literal["title", "rating", "year_desc", "year_asc"] = Query(default="title"),
):
    with get_db() as conn:
        return MovieService(conn).browse_movies(
            keyword=keyword,
            year=year,
            genre_id=genreId,
            director_id=directorId,
            sort=sort,
        )


@router.get("/years", response_model=List[int])
def list_years():
    with get_db() as conn:
        return MovieService(conn).get_years()


@router.get("/details", response_model=MovieDetailsDTO)
def movie_details_query(id: int = Query(..., gt=0)):
    with get_db() as conn:
        return MovieService(conn).get_movie_details(id)


@router.get("/actor", response_model=List[MovieSummaryDTO])
def movies_by_actor(id: int = Query(..., gt=0)):
    with get_db() as conn:
        return MovieService(conn).get_actor_filmography(id)


@router.get("/director", response_model=List[MovieSummaryDTO])
def movies_by_director(id: int = Query(..., gt=0)):
    with get_db() as conn:
        return MovieService(conn).get_director_filmography(id)


@router.get("/activity")
def catalog_activity():
    """Return public catalog changes, without user information."""
    with get_db() as conn:
        if conn.dialect != "mysql":
            return {"available": False, "events": []}
        rows = conn.execute("""
            SELECT ActivityID, Title, ReleaseYear, EventType, OccurredAt
            FROM movie_activity
            ORDER BY ActivityID DESC LIMIT 10
        """).fetchall()
        return {
            "available": True,
            "events": [
                {"id": r["ActivityID"], "title": r["Title"],
                 "year": r["ReleaseYear"], "event": r["EventType"],
                 "time": str(r["OccurredAt"])}
                for r in rows
            ],
        }


@router.get("/{movie_id}/counts")
def movie_counts(movie_id: int = Path(..., gt=0)):
    """Preserve both original counts and expose the new analysis."""
    with get_db() as conn:
        if conn.dialect == "mysql":
            # fetchall closes each cursor and drains MySQL's extra CALL results.
            saves = conn.execute("CALL fv_watchlist_count(?)", (movie_id,)).fetchall()
            if not saves:
                raise NotFoundError("Movie not found")
            ratings = conn.execute("CALL fv_review_count(?)", (movie_id,)).fetchall()[0]
        else:
            saves = conn.execute(
                WATCHLIST_INSIGHTS_SQL.replace("p_movie_id", "?"), (movie_id,)
            ).fetchall()
            if not saves:
                raise NotFoundError("Movie not found")
            ratings = conn.execute(
                REVIEW_INSIGHTS_SQL.replace("p_movie_id", "?"), (movie_id,)
            ).fetchall()[0]

        saved = saves[0]
        return {
            "reviews": int(ratings["ReviewCount"]),
            "watchlists": int(saved["WatchlistCount"]),
            "ratings": {
                "average": ratings["MeanRating"],
                "high": int(ratings["HighCount"]),
                "mid": int(ratings["MidCount"]),
                "low": int(ratings["LowCount"]),
                "highPercent": ratings["HighPercent"],
            },
            "ranking": {
                "rank": int(saved["SaveRank"]),
                "movies": int(saved["FilmTotal"]),
                "tied": int(saved["TieSize"]),
                "average": float(saved["MeanSaves"]),
            },
        }


@router.get("/{movie_id}", response_model=MovieDetailsDTO)
def movie_details_path(movie_id: int = Path(..., gt=0)):
    with get_db() as conn:
        return MovieService(conn).get_movie_details(movie_id)
