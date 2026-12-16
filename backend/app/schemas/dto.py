from datetime import date
import math
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class AuthRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=255)


class UserResponse(BaseModel):
    userId: int
    username: str
    joinDate: Optional[date] = None
    token: Optional[str] = None


class GenreDTO(BaseModel):
    genreId: int
    genreName: str


class ActorDTO(BaseModel):
    actorId: int
    fullName: str
    birthDate: Optional[date] = None
    photoUrl: str
    movieCount: Optional[int] = None


class DirectorDTO(BaseModel):
    directorId: int
    fullName: str
    birthDate: Optional[date] = None
    movieCount: Optional[int] = None


class MovieSummaryDTO(BaseModel):
    movieId: int
    title: str
    releaseYear: int
    runtime: Optional[int] = None
    contentRating: Optional[str] = None
    averageRating: float
    reviewCount: int = 0
    posterUrl: str
    genres: List[str] = []


class MovieCoreDTO(BaseModel):
    movieId: int
    title: str
    description: Optional[str] = None
    releaseYear: int
    runtime: Optional[int] = None
    contentRating: Optional[str] = None
    posterUrl: str


class ReviewDTO(BaseModel):
    reviewId: int
    userId: int
    movieId: int
    username: str
    rating: float
    comment: str
    reviewDate: date


def _validate_finite_rating(val: float) -> float:
    if not math.isfinite(val):
        raise ValueError("Rating must be a finite number")
    return round(val, 1)


def _validate_non_blank_comment(val: str) -> str:
    stripped = val.strip()
    if not stripped:
        raise ValueError("Review comment cannot be empty or whitespace")
    return stripped


class ReviewCreateRequest(BaseModel):
    userId: Optional[int] = Field(default=None, gt=0)
    movieId: int = Field(..., gt=0)
    rating: float = Field(..., ge=1.0, le=10.0)
    comment: str = Field(..., min_length=1, max_length=2000)

    @field_validator("rating")
    @classmethod
    def check_rating(cls, v: float) -> float:
        return _validate_finite_rating(v)

    @field_validator("comment")
    @classmethod
    def check_comment(cls, v: str) -> str:
        return _validate_non_blank_comment(v)


class ReviewUpdateRequest(BaseModel):
    rating: float = Field(..., ge=1.0, le=10.0)
    comment: str = Field(..., min_length=1, max_length=2000)

    @field_validator("rating")
    @classmethod
    def check_rating(cls, v: float) -> float:
        return _validate_finite_rating(v)

    @field_validator("comment")
    @classmethod
    def check_comment(cls, v: str) -> str:
        return _validate_non_blank_comment(v)


class MovieDetailsDTO(BaseModel):
    movie: MovieCoreDTO
    actors: List[ActorDTO]
    directors: List[DirectorDTO]
    genres: List[GenreDTO]
    reviews: List[ReviewDTO]
    averageRating: float
    reviewCount: int


class WatchlistItemDTO(BaseModel):
    movieId: int
    title: str
    releaseYear: int
    runtime: Optional[int] = None
    contentRating: Optional[str] = None
    averageRating: float
    posterUrl: str
    genres: List[str] = []


class WatchlistRequest(BaseModel):
    userId: Optional[int] = Field(default=None, gt=0)
    movieId: int = Field(..., gt=0)
    action: str = Field(default="add", pattern="^(add|remove)$")
