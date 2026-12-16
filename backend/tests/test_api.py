from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import sys
import jwt
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import JWT_ALGORITHM, JWT_SECRET  # noqa: E402
from app.core.rate_limit import auth_rate_limiter  # noqa: E402
from app.db.database import (  # noqa: E402
    CaseInsensitiveRow,
    _translate_placeholders,
    get_db,
    set_db_path,
)
from app.main import create_app  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    auth_rate_limiter.reset()
    test_db = tmp_path / "test_framevault.db"
    set_db_path(test_db)
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    auth_rate_limiter.reset()


def _signup_user(client: TestClient, username: str, password: str = "secret123"):
    res = client.post("/api/auth/signup", json={"username": username, "password": password})
    assert res.status_code == 201, res.text
    return res.json()


def test_health_security_headers_and_seeded_catalog(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "framevault-python"}
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["cache-control"] == "no-store"

    # CORS allows configured local origin and denies arbitrary evil origin
    ok_cors = client.options(
        "/api/movies",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert ok_cors.headers.get("access-control-allow-origin") == "http://localhost:5173"

    evil_cors = client.options(
        "/api/movies",
        headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in evil_cors.headers

    movies = client.get("/api/movies").json()
    actors = client.get("/api/actors").json()
    directors = client.get("/api/directors").json()
    genres = client.get("/api/genres").json()

    assert len(movies) == 97
    assert len(actors) == 101
    assert len(directors) >= 40
    assert len(genres) == 17


def test_auth_validation_tokens_and_rate_limit(client: TestClient):
    # Invalid usernames & weak passwords rejected
    assert client.post("/api/auth/signup", json={"username": "ab", "password": "secret123"}).status_code == 400
    assert client.post("/api/auth/signup", json={"username": "<script>alert(1)</script>", "password": "secret123"}).status_code == 400
    assert client.post("/api/auth/signup", json={"username": "valid_user", "password": "12345"}).status_code == 400
    assert client.post("/api/auth/signup", json={"username": "valid_user", "password": "      "}).status_code == 400

    # Valid signup & case-insensitive duplicate conflict
    body = _signup_user(client, "tester_vault", "password123")
    assert body["username"] == "tester_vault"
    assert body["token"]
    assert client.post("/api/auth/signup", json={"username": "TESTER_VAULT", "password": "password123"}).status_code == 409

    # Wrong password rejected
    assert client.post("/api/auth/login", json={"username": "tester_vault", "password": "wrong"}).status_code == 401

    # Valid login & /me
    login = client.post("/api/auth/login", json={"username": "tester_vault", "password": "password123"})
    assert login.status_code == 200
    token = login.json()["token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["userId"] == body["userId"]

    # Expired token & malformed sub token rejected cleanly with 401 (not 500)
    expired = jwt.encode(
        {"sub": str(body["userId"]), "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    bad_sub = jwt.encode(
        {"sub": "not-an-int", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_sub}"}).status_code == 401

    # Auth rate limiting enforces 429 after threshold
    auth_rate_limiter.reset()
    statuses = [
        client.post("/api/auth/login", json={"username": "tester_vault", "password": "wrong"}).status_code
        for _ in range(21)
    ]
    assert statuses[-1] == 429


def test_movie_search_filter_wildcards_and_bounds(client: TestClient):
    # Wildcard characters should be escaped, not match entire catalog
    assert client.get("/api/movies", params={"keyword": "%"}).json() == []
    assert client.get("/api/movies", params={"keyword": "_"}).json() == []
    assert client.get("/api/actors", params={"keyword": "%"}).json() == []
    assert client.get("/api/directors", params={"keyword": "%"}).json() == []

    # Invalid bounds rejected
    assert client.get("/api/movies", params={"sort": "invalid_sort"}).status_code == 422
    assert client.get("/api/movies", params={"year": 1500}).status_code == 422
    assert client.get("/api/movies/0").status_code == 422
    assert client.get("/api/movies/-5").status_code == 422
    assert client.get("/api/actors/0").status_code == 422
    assert client.get("/api/directors/0").status_code == 422

    # Search keyword
    data = client.get("/api/movies", params={"keyword": "Inception"}).json()
    assert len(data) == 1
    movie_id = data[0]["movieId"]
    assert data[0]["releaseYear"] == 2010

    # Combined year + genre filter
    genres = client.get("/api/genres").json()
    scifi = next(g for g in genres if g["genreName"] == "Sci-Fi")
    filtered = client.get("/api/movies", params={"year": 2010, "genreId": scifi["genreId"]}).json()
    assert any(m["title"] == "Inception" for m in filtered)

    # Sort by rating
    rated = client.get("/api/movies", params={"sort": "rating"}).json()
    assert rated[0]["averageRating"] >= rated[-1]["averageRating"]

    # Details & missing movie
    details = client.get("/api/movies/details", params={"id": movie_id}).json()
    assert details["movie"]["title"] == "Inception"
    assert details["directors"][0]["fullName"] == "Christopher Nolan"
    assert client.get("/api/movies/details", params={"id": 99999}).status_code == 404


def test_actors_and_directors_filmography(client: TestClient):
    actors = client.get("/api/actors", params={"keyword": "DiCaprio"}).json()
    assert len(actors) == 1
    leo_movies = client.get("/api/movies/actor", params={"id": actors[0]["actorId"]}).json()
    titles = {m["title"] for m in leo_movies}
    assert {"Inception", "The Wolf of Wall Street"}.issubset(titles)

    directors = client.get("/api/directors", params={"keyword": "Nolan"}).json()
    assert len(directors) == 1
    nolan_movies = client.get("/api/movies/director", params={"id": directors[0]["directorId"]}).json()
    assert any(m["title"] == "The Dark Knight" for m in nolan_movies)


def test_reviews_auth_idor_validation_and_crud(client: TestClient):
    user_a = _signup_user(client, "reviewer_a", "secret123")
    user_b = _signup_user(client, "reviewer_b", "secret123")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    arrival = client.get("/api/movies", params={"keyword": "Arrival"}).json()[0]
    movie_id = arrival["movieId"]

    # Unauthenticated review rejected
    assert client.post(
        "/api/reviews",
        json={"movieId": movie_id, "rating": 9.0, "comment": "Unauth"},
    ).status_code == 401

    # Impersonation (IDOR) rejected with 403
    assert client.post(
        "/api/reviews",
        json={"userId": user_b["userId"], "movieId": movie_id, "rating": 9.0, "comment": "Spoof"},
        headers=headers_a,
    ).status_code == 403

    # Whitespace-only & out-of-bounds ratings rejected
    assert client.post(
        "/api/reviews",
        json={"movieId": movie_id, "rating": 9.0, "comment": "   "},
        headers=headers_a,
    ).status_code == 422
    assert client.post(
        "/api/reviews",
        json={"movieId": movie_id, "rating": 10.5, "comment": "Too high"},
        headers=headers_a,
    ).status_code == 422

    # Valid review with Unicode/emojis
    created = client.post(
        "/api/reviews",
        json={"movieId": movie_id, "rating": 9.2, "comment": "Brilliant linguistic sci-fi 🎬✨"},
        headers=headers_a,
    )
    assert created.status_code == 201
    review_id = created.json()["reviewId"]

    # Duplicate review rejected with 409
    assert client.post(
        "/api/reviews",
        json={"movieId": movie_id, "rating": 8.0, "comment": "Second attempt"},
        headers=headers_a,
    ).status_code == 409

    # User B cannot edit or delete User A's review
    assert client.put(
        f"/api/reviews/{review_id}",
        json={"rating": 1.0, "comment": "Hijacked"},
        headers=headers_b,
    ).status_code == 403
    assert client.delete(f"/api/reviews/{review_id}", headers=headers_b).status_code == 403

    # User A edit & delete
    edited = client.put(
        f"/api/reviews/{review_id}",
        json={"rating": 9.8, "comment": "Masterpiece on second watch."},
        headers=headers_a,
    )
    assert edited.status_code == 200
    assert edited.json()["rating"] == 9.8

    assert client.delete(f"/api/reviews/{review_id}", headers=headers_a).status_code == 200
    after_del = client.get("/api/movies/details", params={"id": movie_id}).json()
    assert after_del["reviewCount"] == 0
    assert after_del["averageRating"] == 0.0


def test_watchlist_auth_idor_and_cascade(client: TestClient):
    user_a = _signup_user(client, "watcher_a", "secret123")
    user_b = _signup_user(client, "watcher_b", "secret123")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    movie_id = client.get("/api/movies", params={"keyword": "Dune: Part Two"}).json()[0]["movieId"]

    # Unauthenticated watchlist read/write rejected
    assert client.get("/api/watchlist", params={"userId": user_a["userId"]}).status_code == 401
    assert client.get("/api/watchlist/check", params={"userId": user_a["userId"], "movieId": movie_id}).status_code == 401
    assert client.post("/api/watchlist", json={"userId": user_a["userId"], "movieId": movie_id, "action": "add"}).status_code == 401

    # IDOR blocked with 403
    assert client.get("/api/watchlist", params={"userId": user_b["userId"]}, headers=headers_a).status_code == 403
    assert client.post(
        "/api/watchlist",
        json={"userId": user_b["userId"], "movieId": movie_id, "action": "add"},
        headers=headers_a,
    ).status_code == 403

    # Add, idempotent add, check, remove
    assert client.post("/api/watchlist", json={"movieId": movie_id, "action": "add"}, headers=headers_a).json()["inWatchlist"] is True
    assert client.post("/api/watchlist", json={"movieId": movie_id, "action": "add"}, headers=headers_a).status_code == 200
    assert len(client.get("/api/watchlist", headers=headers_a).json()) == 1
    assert client.get("/api/watchlist/check", params={"movieId": movie_id}, headers=headers_a).json()["inWatchlist"] is True

    # Verify DB foreign-key cascade when user is deleted
    client.post("/api/reviews", json={"movieId": movie_id, "rating": 9.0, "comment": "Cascade test"}, headers=headers_a)
    with get_db() as conn:
        conn.execute("DELETE FROM users WHERE UserID = ?", (user_a["userId"],))
        wl_orphans = conn.execute("SELECT COUNT(*) FROM watchlist WHERE UserID = ?", (user_a["userId"],)).fetchone()[0]
        rv_orphans = conn.execute("SELECT COUNT(*) FROM reviews WHERE UserID = ?", (user_a["userId"],)).fetchone()[0]
        assert wl_orphans == 0
        assert rv_orphans == 0


def test_spa_and_static_assets_served(client: TestClient):
    home = client.get("/")
    assert home.status_code == 200
    assert "FrameVault" in home.text

    script_match = re.search(r'src="(/app-assets/[^"]+\.js)"', home.text)
    assert script_match, "Expected built JS bundle reference in index.html"
    assert client.get(script_match.group(1)).status_code == 200

    poster = client.get("/assets/posters/darkknight.jpg")
    assert poster.status_code == 200
    assert poster.headers["content-type"].startswith("image/")

    actor = client.get("/assets/actors/bale.jpg")
    assert actor.status_code == 200
    assert actor.headers["content-type"].startswith("image/")


def test_mysql_adapter_helpers():
    sql = "SELECT * FROM movies WHERE Title LIKE ? AND Description != 'what? 100%'"
    translated = _translate_placeholders(sql, "mysql")
    assert translated == "SELECT * FROM movies WHERE Title LIKE %s AND Description != 'what? 100%%'"

    row = CaseInsensitiveRow(["movieid", "title"], (42, "Inception"))
    assert row[0] == 42
    assert row["MovieID"] == 42
    assert row["movieid"] == 42
    assert row["Title"] == "Inception"
