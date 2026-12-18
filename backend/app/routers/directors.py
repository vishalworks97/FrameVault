from typing import List, Optional
from fastapi import APIRouter, Path, Query

from app.core.exceptions import NotFoundError
from app.db.database import get_db
from app.repositories.director_repo import DirectorRepository
from app.schemas.dto import DirectorDTO

router = APIRouter(prefix="/api/directors", tags=["Directors"])


@router.get("", response_model=List[DirectorDTO])
def list_directors(keyword: Optional[str] = Query(default=None, max_length=100)):
    with get_db() as conn:
        return DirectorRepository(conn).find_all(keyword)


@router.get("/{director_id}", response_model=DirectorDTO)
def get_director(director_id: int = Path(..., gt=0)):
    with get_db() as conn:
        director = DirectorRepository(conn).find_by_id(director_id)
        if not director:
            raise NotFoundError(f"Director {director_id} not found")
        return director
