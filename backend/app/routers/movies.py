from typing import List, Literal, Optional
from fastapi import APIRouter, Path, Query

from app.db.database import get_db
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


@router.get("/{movie_id}", response_model=MovieDetailsDTO)
def movie_details_path(movie_id: int = Path(..., gt=0)):
    with get_db() as conn:
        return MovieService(conn).get_movie_details(movie_id)
