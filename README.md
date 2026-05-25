# ATS API (`ats-api`)

## Environment setup

This service reads configuration from `.env` (loaded automatically via Pydantic Settings).

Create `.env` from `.env.example`:

```powershell
cd E:\ATS-Application\Source\ats-api
Copy-Item .env.example .env
```

### Environment variables

- **ATS_ENV**: Environment name (default: `local`)
- **ATS_APP_NAME**: App display name
- **ATS_API_V1_PREFIX**: API prefix (default: `/api/v1`)
- **ATS_ALLOWED_ORIGINS**: Comma-separated CORS origins (example: `http://localhost:5173`)

- **ATS_DATABASE_URL**: SQLAlchemy DB URL used by the app (example: `sqlite:///./ats.db`)
- **DATABASE_URL**: Optional alias used by some tooling; if present, the app will prefer it

- **ATS_JWT_SECRET**: JWT signing secret (**change in any shared environment**)
- **ATS_ACCESS_TOKEN_MINUTES**: Access token TTL minutes
- **ATS_REFRESH_TOKEN_DAYS**: Refresh token TTL days

- **ATS_PASSWORD_MIN_LENGTH**: Password minimum length
- **ATS_LOCKOUT_MAX_ATTEMPTS**: Max failed login attempts
- **ATS_LOCKOUT_MINUTES**: Lockout duration minutes

- **ATS_REDIS_HOST**: Redis host (default: `localhost`)
- **ATS_REDIS_PORT**: Redis port (default: `6379`)
- **ATS_REDIS_DB**: Redis DB index (default: `0`)
- **ATS_REDIS_PASSWORD**: Redis password (optional)
- **ATS_REDIS_URL**: Optional full Redis URL (example: `redis://localhost:6379/0`)

## Run locally (Windows / PowerShell)

### 1) Create virtual environment and install dependencies

```powershell
cd E:\ATS-Application\Source\ats-api
python -m venv venv
venv\Scripts\Activate
python -m pip install -r requirements.txt
```

```
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### 2) Configure `.env`

Copy `.env.example` to `.env` and update `ATS_DATABASE_URL` (or `DATABASE_URL`) for your database.

If your DB password contains special characters (example: `@`), you must URL-encode them in the connection
string (example: `@` → `%40`).

### 3) Run DB migrations (Alembic)

This repo uses Alembic. Migrations live in `alembic/versions/`.

```powershell
cd E:\ATS-Application\Source\ats-api
venv\Scripts\python.exe -m alembic upgrade head
```

To create a new migration (after changing SQLAlchemy models):

```powershell
python -m alembic revision --autogenerate -m "your message"
```

### 4) Start the API

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Health check: `http://localhost:8000/healthz`

## Tests + coverage

Run unit tests:

```powershell
cd E:\ATS-Application\Source\ats-api
venv\Scripts\pytest.exe
```

Run with coverage report (terminal + HTML):

```powershell
cd E:\ATS-Application\Source\ats-api
venv\Scripts\pytest.exe --cov=app --cov-report=term-missing --cov-report=html
```

Coverage HTML output: `htmlcov/index.html`

## Remove unused database tables

Legacy schema tables that are not wired to the app can be dropped after backup:

```bash
psql "$DATABASE_URL" -f ../data-base/drop-unused-tables.sql
```

`tbl_company_notes` is **kept** — it powers company notes in the UI.

## Phase 1 demo users (prototype login)

The `/api/v1/auth/login` endpoint seeds these demo users on first run:

- `admin@ats.com` / `password`
- `recruiter@ats.com` / `password`
- `manager@ats.com` / `password`

