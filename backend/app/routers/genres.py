from typing import List
from fastapi import APIRouter

from app.db.database import get_db
from app.repositories.genre_repo import GenreRepository
from app.schemas.dto import GenreDTO

router = APIRouter(prefix="/api/genres", tags=["Genres"])


@router.get("", response_model=List[GenreDTO])
def list_genres():
    with get_db() as conn:
        return GenreRepository(conn).find_all()
