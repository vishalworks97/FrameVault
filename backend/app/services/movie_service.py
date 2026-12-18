from typing import Any, List, Optional

from app.core.exceptions import NotFoundError
from app.repositories.actor_repo import ActorRepository
from app.repositories.director_repo import DirectorRepository
from app.repositories.genre_repo import GenreRepository
from app.repositories.movie_repo import MovieRepository
from app.repositories.review_repo import ReviewRepository


class MovieService:
    def __init__(self, conn: Any):
        self.movie_repo = MovieRepository(conn)
        self.actor_repo = ActorRepository(conn)
        self.director_repo = DirectorRepository(conn)
        self.genre_repo = GenreRepository(conn)
        self.review_repo = ReviewRepository(conn)

    def browse_movies(
        self,
        keyword: Optional[str] = None,
        year: Optional[int] = None,
        genre_id: Optional[int] = None,
        director_id: Optional[int] = None,
        sort: str = "title",
    ) -> List[dict]:
        return self.movie_repo.search_and_filter(
            keyword=keyword,
            year=year,
            genre_id=genre_id,
            director_id=director_id,
            sort=sort,
        )

    def get_movie_details(self, movie_id: int) -> dict:
        movie = self.movie_repo.find_by_id(movie_id)
        if not movie:
            raise NotFoundError(f"Movie {movie_id} not found")

        actors = self.actor_repo.find_by_movie(movie_id)
        directors = self.director_repo.find_by_movie(movie_id)
        genres = self.genre_repo.find_by_movie(movie_id)
        reviews = self.review_repo.find_by_movie(movie_id)

        return {
            "movie": {
                "movieId": movie["movieId"],
                "title": movie["title"],
                "description": movie["description"],
                "releaseYear": movie["releaseYear"],
                "runtime": movie["runtime"],
                "contentRating": movie["contentRating"],
                "posterUrl": movie["posterUrl"],
            },
            "actors": actors,
            "directors": directors,
            "genres": genres,
            "reviews": reviews,
            "averageRating": movie["averageRating"],
            "reviewCount": movie["reviewCount"],
        }

    def get_actor_filmography(self, actor_id: int) -> List[dict]:
        actor = self.actor_repo.find_by_id(actor_id)
        if not actor:
            raise NotFoundError(f"Actor {actor_id} not found")
        return self.movie_repo.find_by_actor(actor_id)

    def get_director_filmography(self, director_id: int) -> List[dict]:
        director = self.director_repo.find_by_id(director_id)
        if not director:
            raise NotFoundError(f"Director {director_id} not found")
        return self.movie_repo.find_by_director(director_id)

    def get_years(self) -> List[int]:
        return self.movie_repo.get_available_years()
