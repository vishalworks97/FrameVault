<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:4338ca,50:a21caf,100:e11d48&height=160&text=FrameVault&fontSize=56&fontColor=ffffff&desc=Film%20archive%2C%20reviews%20and%20watchlists&descSize=18&descAlignY=72&fontAlignY=44" alt="FrameVault: film archive, reviews and watchlists" width="100%" />

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-F29111?style=flat-square&logo=mysql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-0F80CC?style=flat-square&logo=sqlite&logoColor=white)
![React](https://img.shields.io/badge/React_19-0891B2?style=flat-square&logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-111111?style=flat-square&logo=vercel&logoColor=white)

A full-stack **Film Archive, Reviews & Watchlist Platform** built with **Python FastAPI**, a normalized **MySQL** database (10-table 3NF schema via `PyMySQL`, with automatic local SQLite fallback) and a **React + Vite + Tailwind CSS** frontend deployed on **Vercel**.

![Films](https://img.shields.io/badge/Films-97-e11d48?style=for-the-badge) ![Actors](https://img.shields.io/badge/Actors-101-7c3aed?style=for-the-badge) ![Directors](https://img.shields.io/badge/Directors-49-d97706?style=for-the-badge) ![Tables](https://img.shields.io/badge/Tables-10-059669?style=for-the-badge)

[Features](#key-features) · [Architecture](#architecture) · [Database](#database) · [Run it](#running-locally) · [Team](#team--module-division)

</div>

---

## Key Features

<img src="https://capsule-render.vercel.app/api?type=rect&color=e11d48&height=4" width="100%" alt="" />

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

<img src="https://capsule-render.vercel.app/api?type=rect&color=7c3aed&height=4" width="100%" alt="" />

```mermaid
flowchart LR
    UI["React UI"] --> R["Routers"] --> S["Services"] --> Repo["Repositories"]
    Repo --> My[("MySQL")]
    Repo -. fallback .-> Lite[("SQLite")]

    classDef ui fill:#0891b2,stroke:#155e75,color:#fff
    classDef api fill:#7c3aed,stroke:#4c1d95,color:#fff
    classDef db fill:#d97706,stroke:#92400e,color:#fff
    class UI ui
    class R,S,Repo api
    class My,Lite db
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

<img src="https://capsule-render.vercel.app/api?type=rect&color=059669&height=4" width="100%" alt="" />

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

<img src="https://capsule-render.vercel.app/api?type=rect&color=d97706&height=4" width="100%" alt="" />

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

<img src="https://capsule-render.vercel.app/api?type=rect&color=0891b2&height=4" width="100%" alt="" />

| Contributor | GitHub | Responsibility |
| :--- | :--- | :--- |
| ![Vishal Kumar](https://img.shields.io/badge/Vishal_Kumar-7c3aed?style=flat-square) | [`@vishalworks97`](https://github.com/vishalworks97) | Core FastAPI setup, JWT & PBKDF2 security, schemas, Auth & Watchlist APIs, Vercel config & API tests |
| ![Mohsin Abbas](https://img.shields.io/badge/Mohsin_Abbas-059669?style=flat-square) | [`@mohsinkhuhro`](https://github.com/mohsinkhuhro) | MySQL/SQLite 3NF schema DDL, seed data script, DB integrity tests & media assets |
| ![Azhan Ali](https://img.shields.io/badge/Azhan_Ali-2563eb?style=flat-square) | [`@Azhan-Ali55`](https://github.com/Azhan-Ali55) | Movies, Actors, Directors, Genres & Reviews routers, services & SQL repositories |
| ![Hassan Ali](https://img.shields.io/badge/Hassan_Ali-d97706?style=flat-square) | [`@hassaanalikhoso`](https://github.com/hassaanalikhoso) | Complete React 19 + Vite + Tailwind CSS UI & asset build pipeline |
| ![khayyat786](https://img.shields.io/badge/khayyat786-e11d48?style=flat-square) | [`@khayyat786`](https://github.com/khayyat786) | Project documentation, Phase 1 proposal, ER design documentation & related reports |

<div align="center">

[Back to top](#key-features)

</div>
