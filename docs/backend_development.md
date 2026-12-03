# Backend Development Guide — Landslide-WebGIS

> Historical development notes. Current final LR integration uses 3500 m and 48 inputs including rain_24h_mm. Follow [backend README](../backend/README.md), [API contract](api_specification.md#310-final-lr-assessment), and [QGIS import guide](qgis_postgis_setup.md). Disabled-scoring descriptions below refer to the earlier milestone.

## 1. Purpose

This document defines the development conventions and setup instructions for the Landslide-WebGIS backend.

The backend uses:
- Python
- FastAPI
- PostgreSQL
- PostGIS
- SQLAlchemy
- Pydantic
- Alembic
- Pytest

Python dependencies are pinned in `backend/requirements.txt` and included by the root `requirements.txt`. The PostGIS Raster extension is installed/enabled in PostgreSQL, not through pip.

## 2. Backend Responsibilities

The backend is responsible for:

1. Connecting to PostgreSQL/PostGIS.
2. Managing study area and GIS layer metadata.
3. Providing susceptibility map metadata.
4. Returning dissolved province boundaries from PostGIS.
5. Reading the 12 aligned PostGIS Raster layers and extracting the fixed-5-km feature vector.
6. Keeping rainfall/event/alert endpoints separate until their data and rules are available.
7. Integrating with configured GeoServer WMS layers.

QGIS prepares the source GIS data; the API reads imported raster pixels from PostGIS schema `raster_data` and does not open local GeoTIFF files. `POST /api/v1/predictions/features` returns the 47-feature vector. Model scoring remains disabled until a trained bundle and a PostGIS source-fingerprint validator are available. Rainfall, historical events, and the selected date are not part of the feature vector.

## 3. Recommended Project Structure

```text
backend/
├── README.md
├── requirements.txt
├── .env.example
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── dependencies.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py
│   │       └── endpoints/
│   │           ├── health.py
│   │           ├── study_areas.py
│   │           ├── layers.py
│   │           ├── susceptibility_maps.py
│   │           ├── landslide_events.py
│   │           ├── rainfall.py
│   │           └── alerts.py
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   ├── models/
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   └── utils/
├── tests/
│   ├── conftest.py
│   ├── test_health.py
│   ├── test_study_areas.py
│   └── test_alerts.py
└── migrations/
```

### Folder Responsibilities

| Folder | Responsibility |
|---|---|
| `api/` | HTTP routes and request handling |
| `core/` | Configuration and database connection |
| `models/` | SQLAlchemy database models |
| `schemas/` | Pydantic request and response schemas |
| `repositories/` | Database query operations |
| `services/` | Business logic and external integrations |
| `utils/` | Shared helper functions |
| `tests/` | Automated tests |
| `migrations/` | Alembic migration files |

Routes should not contain complex business logic or large database queries. Keep responsibilities separated.

## 4. Development Environment

### 4.1 Requirements

- Python 3.11 or another agreed supported version.
- PostgreSQL with PostGIS and PostGIS Raster installed.
- Git.
- VS Code or another Python IDE.

The team should use the same Python version and dependency file.

### 4.2 Create a Virtual Environment

From the project root:

```bash
cd backend

python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 4.3 Environment Variables

Create a local `.env` file based on `.env.example`.

Example `.env.example`:

```env
APP_NAME=Landslide-WebGIS API
APP_ENV=development
DEBUG=false
API_V1_PREFIX=/api/v1
DB_HOST=localhost
DB_PORT=5432
DB_NAME=landslide_webgis
DB_USER=landslide_user
DB_PASSWORD=change_me
DB_COMMAND_TIMEOUT_SECONDS=30
MAP_SERVICE_BASE_URL=
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
RESEARCH_ROOT=
RESEARCH_PYTHON=
RESEARCH_MODEL_PATH=
PREDICTION_TIMEOUT_SECONDS=180
RAINFALL_PROVIDER=
RAINFALL_API_KEY=
```

Important:
- `.env` must not be committed.
- `.env.example` may be committed.
- Never put real credentials in source code or README files.
- Use environment variables for deployment-specific configuration.
- GeoServer WMS is used by the current frontend; enable GeoServer CORS for the frontend origin.
- Do not configure a local raster directory: runtime feature extraction uses `raster_data` in the configured PostgreSQL database.
- `RESEARCH_PYTHON` and `RESEARCH_MODEL_PATH` are reserved for future scoring integration. The current API does not produce model scores.

## 5. Database Connection

Use SQLAlchemy for database access.

Recommended components:
- SQLAlchemy ORM for database models.
- Psycopg for PostgreSQL connectivity.
- GeoAlchemy2 where PostGIS geometry columns are managed through the ORM.
- Alembic for schema migrations.

The database connection should be created centrally in `app/core/database.py`.

Use a session dependency for API requests. Ensure sessions are closed after each request.

The application should fail clearly when the database connection cannot be established, without exposing credentials.

## 6. Application Configuration

Use Pydantic Settings or an equivalent centralized configuration approach.

Configuration should include:
- Application name.
- Environment.
- Debug mode.
- API prefix.
- Database connection.
- Map service URL.
- Rainfall provider settings.

Do not scatter environment variable access throughout route files.

## 7. API Development

All version 1 routes should be registered under:

`/api/v1`

Use the API contract defined in:

`docs/api_specification.md`

Recommended implementation order:

1. Health check.
2. Province GeoJSON boundaries.
3. Study areas and GIS-layer metadata.
4. GLiM attributes.
5. PostGIS raster feature extraction and explicit model readiness.
6. Existing rainfall, event, map, and alert catalog endpoints.

Each endpoint should:
- Validate input parameters.
- Use Pydantic response schemas.
- Handle missing resources.
- Return appropriate HTTP status codes.
- Avoid exposing internal filesystem paths.
- Be covered by tests.

## 8. Database Migrations

Use Alembic to manage schema changes.

Initial workflow:

1. Create the initial database schema.
2. Generate or write the initial Alembic migration.
3. Apply migrations to the development database.
4. Verify that the schema matches `database/schema.sql`.
5. Commit migration files.

`database/schema.sql` should remain the documented initial schema or setup script. Alembic migrations should track subsequent schema changes.

Do not independently modify the database schema without updating the SQL script, migrations and database design documentation.

## 9. Testing

Use Pytest and FastAPI TestClient or an equivalent supported HTTP test client.

Minimum test cases:

| Test | Expected result |
|---|---|
| Health endpoint | Returns successful response |
| Database connectivity | Database connection succeeds |
| Province boundaries | Returns valid GeoJSON from PostGIS |
| Prediction status | Reports PostGIS readiness and unavailable model/runtime |
| PostGIS feature request | Returns the 47-feature vector or an explicit coverage/AOI status |
| Prediction request | Returns `503 MODEL_UNAVAILABLE` until model provenance validation is implemented |
| Unknown study area | Returns 404 |
| GIS layer list | Returns metadata |
| Susceptibility map list | Returns map metadata |
| Rainfall filtering | Filters by time and study area |
| Alert list | Returns alert records |
| Invalid query parameters | Returns validation error |

Use test records clearly marked as development data.

Tests should not depend on a real rainfall API or external map service during the first milestone.

## 10. Running the Backend

Start the development server from the `backend/` directory:

```bash
uvicorn app.main:app --reload
```

Expected local URLs:

- API: `http://localhost:8000`
- Health check: `http://localhost:8000/api/v1/health`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

The database must be running and the local environment variables must be configured before starting the application.

## 11. Coding Conventions

- Use `snake_case` for Python functions and variables.
- Use descriptive names for API routes and database fields.
- Keep route handlers small.
- Put business logic in services.
- Put reusable database queries in repositories.
- Use Pydantic schemas for API input and output.
- Use type hints.
- Add docstrings to non-obvious functions.
- Do not commit secrets, local virtual environments or database dumps.

## 12. Development Milestones

### Milestone 1 — Foundation

- Environment setup.
- PostgreSQL/PostGIS connection.
- Initial schema.
- Seed data.
- FastAPI application.
- Health endpoint.
- Basic GET endpoints.
- Automated tests.
- Setup documentation.

### Milestone 2 — GIS and model integration

- Load province boundaries and selected vectors into PostGIS.
- Enable `postgis_raster` and import all 12 aligned model-input rasters to schema `raster_data`.
- Publish required raster/vector layers in GeoServer.
- Verify `/api/v1/predictions/features` against the PostGIS tables.
- Implement source-fingerprint validation before enabling model scoring.
- Keep inference scores separate from rainfall and warnings.

### Milestone 3 — Rainfall and Alerts

- Select and integrate rainfall provider.
- Normalize rainfall records.
- Implement documented warning rules.
- Store alert history.
- Test warning evaluation.

## 13. Definition of Done

Milestone 1 is complete when:

- The backend can be installed from documented instructions.
- PostgreSQL/PostGIS connection works.
- The initial schema can be created reproducibly.
- Seed data can be loaded.
- FastAPI starts successfully.
- `/api/v1/health` works.
- The agreed GET endpoints return valid development data.
- Automated tests pass.
- Swagger documentation is available.
- No credentials or local-only files are committed.
