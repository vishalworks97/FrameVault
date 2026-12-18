from typing import List, Optional
from fastapi import APIRouter, Path, Query

from app.core.exceptions import NotFoundError
from app.db.database import get_db
from app.repositories.actor_repo import ActorRepository
from app.schemas.dto import ActorDTO

router = APIRouter(prefix="/api/actors", tags=["Actors"])


@router.get("", response_model=List[ActorDTO])
def list_actors(keyword: Optional[str] = Query(default=None, max_length=100)):
    with get_db() as conn:
        return ActorRepository(conn).find_all(keyword)


@router.get("/{actor_id}", response_model=ActorDTO)
def get_actor(actor_id: int = Path(..., gt=0)):
    with get_db() as conn:
        actor = ActorRepository(conn).find_by_id(actor_id)
        if not actor:
            raise NotFoundError(f"Actor {actor_id} not found")
        return actor
