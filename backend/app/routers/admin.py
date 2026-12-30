import os
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel, Field, StringConstraints
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.db.database import get_db, INTEGRITY_ERRORS
from app.repositories.user_repo import UserRepository
from app.repositories.movie_repo import MovieRepository
from app.routers.deps import require_token_user
from app.schemas.dto import MovieSummaryDTO

router = APIRouter(prefix="/api/admin", tags=["Admin"])
PositiveID = Annotated[int, Field(gt=0)]

class MovieCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    releaseYear: int = Field(ge=1888, le=2100)
    runtime: Optional[int] = Field(default=None, gt=0, le=10000)
    description: str = Field(default="", max_length=10000)
    posterUrl: str = Field(default="", max_length=512)
    contentRating: str = Field(default="", max_length=20)
    genreIds: list[PositiveID] = Field(default_factory=list, max_length=100)
    actorIds: list[PositiveID] = Field(default_factory=list, max_length=100)
    directorIds: list[PositiveID] = Field(default_factory=list, max_length=100)

def require_admin(user: dict = Depends(require_token_user)):
    allowed = {part.strip() for part in os.getenv("FRAMEVAULT_ADMIN_IDS", "").split(",")}
    with get_db() as conn:
        if str(user["userId"]) not in allowed or not UserRepository(conn).find_by_id(user["userId"]):
            raise ForbiddenError("Administrator access required")
    return user

@router.get("/access")
def admin_access(user: dict = Depends(require_admin)):
    return {"isAdmin": True}

@router.post("/movies", response_model=MovieSummaryDTO, status_code=201)
def add_movie(payload: MovieCreate, user: dict = Depends(require_admin)):
    with get_db() as conn:
        try:
            movie_id = conn.insert_returning_id(
                "INSERT INTO movies (Title, ReleaseYear, Runtime, Description, PosterURL, ContentRating) VALUES (?, ?, ?, ?, ?, ?)",
                (payload.title, payload.releaseYear, payload.runtime, payload.description, payload.posterUrl, payload.contentRating),
                "MovieID",
            )
            for table, column, ids in (
                ("movie_genres", "GenreID", payload.genreIds),
                ("movie_cast", "ActorID", payload.actorIds),
                ("movie_directors", "DirectorID", payload.directorIds),
            ):
                conn.executemany(f"INSERT INTO {table} (MovieID, {column}) VALUES (?, ?)", [(movie_id, i) for i in set(ids)])
            return MovieRepository(conn).find_by_id(movie_id)
        except INTEGRITY_ERRORS as exc:
            raise ValidationError("Invalid movie data or related genre, actor or director ID") from exc

@router.delete("/movies/{movie_id}", status_code=204)
def delete_movie(movie_id: int = Path(..., gt=0), user: dict = Depends(require_admin)):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM movies WHERE MovieID = ?", (movie_id,))
        try:
            if cursor.rowcount == 0:
                raise NotFoundError("Movie not found")
        finally:
            cursor.close()
    return Response(status_code=204)
