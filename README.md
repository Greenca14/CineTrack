# CineTrack

CineTrack is a web application for keeping a personal movie diary. Users can
search a movie catalog, record watched films, organize a library, and share
their activity with other users.

## Features

- Register, sign in, restore a session, and sign out.
- Browse a paginated, 10-film popular catalog and search PoiskKino.
- Open a film card with the full description, series/seasons data, ratings,
  cast, budget and premiere details.
- Add diary entries with a rating, review, watch date, and rewatch flag.
- Edit, filter, paginate, import, and export diary entries.
- Import and export diary data as CSV.
- Maintain a watchlist and a personal film library.
- Set film statuses and mark favorite films.
- View public profiles and viewing statistics.
- Follow users and browse a feed of their activity.
- Generate a yearly viewing card as a PNG image.

## Technology

| Area | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query |
| Backend | Python 3.11+, FastAPI, Pydantic, SQLAlchemy async |
| Database | SQLite by default; SQLAlchemy and Alembic migrations |
| Cache and token revocation | Redis |
| Film search | PoiskKino API |

## Repository layout

```text
backend/
  app/
    core/       Settings, security, and dependencies
    db/         Database setup and SQLAlchemy models
    repositories/
    routers/    FastAPI endpoints
    schemas/    API request and response models
    services/   Business logic and external integrations
  tests/        Backend API and integration tests
  alembic/      Database migrations
frontend/
  src/
    app/        Application shell and routing
    features/   Authentication, diary, films, library, profile, and social UI
    shared/     Shared hooks and API utilities
docs/
  qa/           Test plan, manual test cases, and bug-report template
```

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- Redis
- A PoiskKino API key

## Configuration

Create local environment files from the examples. Run backend commands from
the `backend` directory because its settings load `.env` from the current
working directory.

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

Configure `backend\.env`:

| Variable | Purpose |
|---|---|
| `APP_NAME` | API application name |
| `DEBUG` | Enables debug mode and SQL query logging |
| `SECRET_KEY` | Secret used to sign tokens; replace the example value with a securely generated key |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token lifetime |
| `REFRESH_COOKIE_SECURE` | Optional secure-cookie override; when unset, follows `DEBUG` |
| `DATABASE_URL` | SQLAlchemy async database URL; the example uses local SQLite |
| `REDIS_URL` | Redis connection URL |
| `POISKKINO_API_KEY` | API key for the film catalog |
| `POISKKINO_BASE_URL` | Film catalog API base URL |
| `POISKKINO_MAX_PAGE` | Deepest catalog page the current plan can open; defaults to `10` (demo plan) |
| `ALLOW_DEGRADED_AUTH_STORE` | When `true` (default), sessions keep working without Redis; refresh-token revocation is disabled and logged |

Configure `frontend\.env`:

| Variable | Purpose |
|---|---|
| `VITE_API_URL` | Backend base URL; defaults to `http://localhost:8000` |

Do not commit real API keys, secret keys, passwords, or production environment
files. The backend allows credentialed CORS requests from the Vite development
origins on ports `5173` and `5174`, using either `localhost` or `127.0.0.1`.

## Run locally

Start Redis before running the backend; its address must match `REDIS_URL`.
Redis stores the shared film cache and the refresh-token revocation list. When
Redis is unavailable the API keeps working in a degraded mode: the film cache
falls back to a per-process cache and refresh/logout skip revocation with a
warning (`ALLOW_DEGRADED_AUTH_STORE`). On Windows, Redis can run in WSL. The
backend also needs a valid PoiskKino API key for live film browsing and search.

### Docker Compose

From the repository root, make sure `backend\.env` exists and has a valid
`POISKKINO_API_KEY`, then start all services:

```powershell
docker compose up --build -d
```

The frontend is available at `http://localhost:5173`, the backend at
`http://localhost:8000`, and Redis at `localhost:6379`. Compose runs database
migrations before starting the backend. The backend uses the Compose Redis
service and keeps its SQLite database in `backend\cinetrack.db`.

If a Redis container from an earlier standalone run is already using port
`6379`, stop it once before starting Compose:

```powershell
docker stop cinetrack-redis
```

Stop any other service already using port `8000` before starting Compose.

View service logs or stop the Compose services with:

```powershell
docker compose logs -f
docker compose down
```

### Backend

```powershell
Set-Location backend
uv sync --group dev
Copy-Item .env.example .env
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`. Interactive API
documentation is available at `http://localhost:8000/docs`; the health
endpoint is `http://localhost:8000/health`.

### Frontend

In a second terminal:

```powershell
Set-Location frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

The frontend is available at `http://localhost:5173`.

## Tests and quality checks

Run backend tests from the `backend` directory:

```powershell
Set-Location backend
uv run pytest -q
```

Run frontend lint and production build from the `frontend` directory:

```powershell
Set-Location frontend
npm run lint
npm run build
```

The repository includes backend automated tests and QA documentation. The
manual test catalog is in [`docs/qa/TEST_CASES.md`](docs/qa/TEST_CASES.md);
the test plan is in [`docs/qa/TEST_PLAN.md`](docs/qa/TEST_PLAN.md), and the
bug-report template is in [`docs/qa/BUG_REPORTS.md`](docs/qa/BUG_REPORTS.md).
Frontend end-to-end tests are not currently configured.

## API overview

| Area | Endpoints |
|---|---|
| Health | `GET /health` |
| Authentication | `POST /auth/register`, `/auth/login`, `/auth/token` (OAuth2 form for Swagger), `/auth/refresh`, `/auth/logout`; `GET /auth/me` |
| Films | `GET /films/catalog?page={page}`; `GET /films/search?q={query}&page={page}`; `GET /films/{kinopoisk_id}` |
| Diary | `GET` and `POST /entries`; `PATCH` and `DELETE /entries/{entry_id}` |
| Diary import/export | `POST /entries/import`; `GET /entries/export` |
| Library | `GET` and `POST /library`; `PATCH` and `DELETE /library/{user_film_id}` |
| Watchlist | `GET` and `POST /watchlist`; `DELETE /watchlist/{user_film_id}` |
| Profiles | `GET /users/{username}`; `GET /users/{username}/stats` |
| Social | `GET`, `POST`, and `DELETE /users/{username}/follow`; `GET /feed` |
| Year card | `GET /me/year-card?year={year}` |

Protected endpoints require a bearer access token. Refresh tokens are stored
in an HttpOnly cookie.

## QA documentation

The QA documents describe the current product behavior and its known
coverage gaps. Their expectations are provisional where product requirements
are not defined. Review and agree on those expectations before using the
catalog as release acceptance criteria.
