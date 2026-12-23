<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:1e1b4b,100:4338ca&height=160&text=FrameVault&fontSize=56&fontColor=ffffff&desc=Film%20archive%2C%20reviews%20and%20watchlists&descSize=18&descAlignY=72&fontAlignY=44" alt="FrameVault: film archive, reviews and watchlists" width="100%" />

![Python](https://img.shields.io/badge/Python-4338ca?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-4338ca?style=flat-square&logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4338ca?style=flat-square&logo=mysql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-4338ca?style=flat-square&logo=sqlite&logoColor=white)
![React](https://img.shields.io/badge/React_19-4338ca?style=flat-square&logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-4338ca?style=flat-square&logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-4338ca?style=flat-square&logo=tailwindcss&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-4338ca?style=flat-square&logo=vercel&logoColor=white)

A full-stack **Film Archive, Reviews & Watchlist Platform** built with **Python FastAPI**, a normalized **MySQL** database (10-table 3NF schema via `PyMySQL`, with automatic local SQLite fallback) and a **React + Vite + Tailwind CSS** frontend deployed on **Vercel**.

**97** films &nbsp;|&nbsp; **101** actors &nbsp;|&nbsp; **49** directors &nbsp;|&nbsp; **10** tables

[Features](#key-features) · [Architecture](#architecture) · [Database](#database) · [Run it](#running-locally) · [Team](#team--module-division)

</div>

---

## Key Features

Select a feature to see the details.

<details>
<summary><b>User authentication & security</b></summary>

- Salted `PBKDF2-HMAC-SHA256` password hashing
- `HS256` JWT sessions
- Sliding-window rate limiting on authentication
- Server-side ownership checks (anti-IDOR)

</details>

<details>
<summary><b>Catalog & talent discovery</b></summary>

- Filter 97 films by keyword, release year, genre or director
- Sort by title, year or live community score
- Browse 101 actors and 49 directors with filmographies

</details>

<details>
<summary><b>Reviews & dynamic ratings</b></summary>

- Continuous `1.0–10.0` ratings
- One review per user per movie
- Batch SQL rating aggregation

</details>

<details>
<summary><b>Personal watchlist (My Vault)</b></summary>

- Idempotent save and remove
- Queue isolated for each authenticated user

</details>

<details>
<summary><b>Cloud MySQL ready</b></summary>

- Connects to Cloud MySQL (e.g. TiDB Cloud Serverless)
- Configure with `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`, or with `MYSQL_URL` / `DATABASE_URL`
- Falls back to local SQLite with zero configuration

</details>

## Architecture

```mermaid
flowchart LR
    UI["React UI"] --> R["Routers"] --> S["Services"] --> Repo["Repositories"]
    Repo --> My[("MySQL")]
    Repo -. fallback .-> Lite[("SQLite")]

    classDef node fill:#eef2ff,stroke:#4338ca,color:#1e1b4b
    class UI,R,S,Repo,My,Lite node
```

<details>
<summary><b>Project structure</b></summary>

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

</details>

## Database

<details>
<summary><b>Show the ER diagram (10 tables)</b></summary>

```mermaid
erDiagram
    movies ||--o{ movie_cast : has
    actors ||--o{ movie_cast : "acts in"
    movies ||--o{ movie_directors : has
    directors ||--o{ movie_directors : directs
    movies ||--o{ movie_genres : has
    genres ||--o{ movie_genres : labels
    users ||--o{ watchlist : saves
    movies ||--o{ watchlist : "saved in"
    users ||--o{ reviews : writes
    movies ||--o{ reviews : receives
```

</details>

## Running Locally

> [!NOTE]
> These steps work once all modules are merged.

**1. Start the FastAPI backend**

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**2. Run the tests** (in a second terminal, inside `backend/`)

```bash
pytest -v
```

**3. Open the app**

| App | Swagger API docs |
| :---: | :---: |
| http://localhost:8000 | http://localhost:8000/docs |

## Team & Module Division

| Contributor | GitHub | Responsibility |
| :--- | :--- | :--- |
| **Vishal Kumar** | [`@vishalworks97`](https://github.com/vishalworks97) | Core FastAPI setup, JWT & PBKDF2 security, schemas, Auth & Watchlist APIs, Vercel config & API tests |
| **Mohsin Abbas** | [`@mohsinkhuhro`](https://github.com/mohsinkhuhro) | MySQL/SQLite 3NF schema DDL, seed data script, DB integrity tests & media assets |
| **Azhan Ali** | [`@Azhan-Ali55`](https://github.com/Azhan-Ali55) | Movies, Actors, Directors, Genres & Reviews routers, services & SQL repositories |
| **Hassan Ali** | [`@hassaanalikhoso`](https://github.com/hassaanalikhoso) | Complete React 19 + Vite + Tailwind CSS UI & asset build pipeline |
| **khayyat786** | [`@khayyat786`](https://github.com/khayyat786) | Project documentation, Phase 1 proposal, ER design documentation & related reports |

<div align="center">

[Back to top](#key-features)

</div>
