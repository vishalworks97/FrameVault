# FrameVault

A full-stack **Film Archive, Reviews & Watchlist Platform** built with **Python FastAPI**, a normalized **MySQL** relational database (10-table 3NF schema via `PyMySQL`, with automatic local SQLite fallback), and a **React + Vite + Tailwind CSS** frontend deployed on **Vercel**.

## Team & Module Division

| Contributor | GitHub | Responsibility |
| :--- | :--- | :--- |
| **Vishal Kumar** | `@vishalworks97` | Core FastAPI setup, JWT & PBKDF2 security, schemas, Auth & Watchlist APIs, Vercel config & API tests |
| **Mohsin Abbas** | `@mohsinkhuhro` | MySQL/SQLite 3NF schema DDL, seed data script, DB integrity tests & media assets |
| **Azhan Ali** | `@Azhan-Ali55` | Movies, Actors, Directors, Genres & Reviews routers, services & SQL repositories |
| **Hassan Ali** | `@hassaanalikhoso` | Complete React 19 + Vite + Tailwind CSS UI & asset build pipeline |
| **khayyat786** | [`@khayyat786`](https://github.com/khayyat786) | Project documentation, Phase 1 proposal, ER design documentation & related reports |

## Project Architecture

```text
FrameVault/
├── api/
│   └── index.py            # Vercel Python serverless entrypoint
├── assets/
│   ├── posters/            # 97 film poster images
│   └── actors/             # 101 actor portrait images
├── backend/
│   ├── app/
│   │   ├── core/           # Env config, PBKDF2 hashing, HS256 JWT, rate limiting & exceptions
│   │   ├── db/             # MySQL (PyMySQL) & SQLite 3NF schema DDL + seed dataset
│   │   ├── schemas/        # Pydantic v2 DTO models & validation
│   │   ├── repositories/   # Parameterized raw SQL data-access layer
│   │   ├── services/       # Business rules, ownership checks & catalog aggregation
│   │   ├── routers/        # FastAPI REST endpoints (/api/auth, /movies, /reviews, /watchlist...)
│   │   └── main.py         # App factory, CORS, security headers, static & SPA routes
│   ├── tests/              # Pytest API & database integrity suites
│   └── requirements.txt
├── frontend/               # React 19 + Vite + Tailwind CSS frontend
├── scripts/                # Build helper copying posters & actor portraits
├── requirements.txt        # Root dependencies for Vercel Python runtime
└── vercel.json             # Vercel full-stack build & function config
```

## Key Features

- **User Authentication & Security:** Salted `PBKDF2-HMAC-SHA256` password hashing, `HS256` JWT sessions, sliding-window auth rate limiting, and server-side ownership checks (anti-IDOR).
- **Catalog & Talent Discovery:** Filter 97 films by keyword, release year, genre, or director; sort by title, year, or live community score; browse 101 actors and 49 directors with filmographies.
- **Reviews & Dynamic Ratings:** Continuous `1.0–10.0` ratings with one-review-per-user-per-movie enforcement and batch SQL rating aggregation.
- **Personal Watchlist (My Vault):** Idempotent save/remove queue isolated per authenticated user.
- **Cloud MySQL Ready:** Connects to Cloud MySQL (e.g. TiDB Cloud Serverless) via `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` or `MYSQL_URL` / `DATABASE_URL`, with zero-config local SQLite fallback.

## Running Locally (Once All Modules Are Merged)

```bash
# 1. Start the FastAPI backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 2. Run tests
pytest -v
```

Open `http://localhost:8000` (or `http://localhost:8000/docs` for Swagger API docs).
