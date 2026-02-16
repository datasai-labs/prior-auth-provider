# Prior Auth Provider Demo

Databricks Apps demo for prior authorization workflows with a FastAPI backend, React frontend, and Unity Catalog-backed data and document handling.

## Features

- Upload and process prior auth PDF forms with OCR + field extraction using ai_parse_document()
- Prior auth analytics dashboard with payer and denial insights
- Databricks SQL-backed API endpoints for app data access
- SPA frontend with MUI components and React Query data fetching
- Databricks Apps-compatible deployment via single `app.yaml`

## Deployment (Databricks CLI + Databricks Apps)

This repo is intended to be deployed with the Databricks CLI in two phases:

1. Provision/run data infrastructure via DAB (`databricks.yml`).
2. Create and deploy the Databricks App (`app.yaml` + source code).

### Prerequisites

- Databricks CLI installed and authenticated (`databricks auth login` or profile-based auth).
- Access to:
  - Unity Catalog (catalog/schema create/use/select as needed)
  - Serverless SQL warehouse
  - Databricks Apps

### Step 1: Local setup after cloning repo

1. `cd prior-auth-provider`
2. `python3 -m venv .venv && source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. `cd frontend && npm ci && cd ..`

### Step 2: Deploy infrastructure and run notebooks via Databricks CLI

Use `databricks.yml` to deploy bundle resources and run notebook tasks:

1. `databricks bundle validate -t dev`
2. `databricks bundle deploy -t dev`
3. `databricks bundle run build_demo_tables -t dev`

The `build_demo_tables` job runs these notebooks from `notebooks/`:

- `notebooks/01_seed_reference_data.ipynb`
- `notebooks/02_generate_domain_data.ipynb`
- `notebooks/04_build_gold_views.ipynb`
- `notebooks/06_deploy_genie_space.ipynb`

Use custom variables when needed:

- `databricks bundle deploy -t dev --var="catalog=<your_catalog>"`
- `databricks bundle run build_demo_tables -t dev`
- Optional warehouse override: `databricks bundle deploy -t dev --var="catalog=<your_catalog>" --var="genie_warehouse_id=<sql_warehouse_id>"`

### Step 3: Configure Databricks App settings

Update `app.yaml` for your workspace:

- Set `resources.sql-warehouse` to your SQL warehouse ID.
- Keep `DATABRICKS_SQL_WAREHOUSE_HTTP_PATH` mapped with `valueFrom: sql-warehouse`.
- Set `DATABRICKS_CATALOG` and `DATABRICKS_SCHEMA`.
- Set `UC_VOLUME_PATH` to an existing UC volume path (for example `/Volumes/<catalog>/<schema>/<volume>`).
- Set `GENIE_SPACE_TITLE` as desired. Leave `GENIE_SPACE_ID` empty for title-based auto-resolution.

### Step 4: Create and deploy the Databricks App

Create the app once (skip if it already exists):

- `databricks apps create prior-auth-provider`

Deploy source code to Databricks Apps:

- `databricks apps deploy prior-auth-provider --source-code-path .`

### Pre-push hygiene (avoid shipping local artifacts)

This repo is configured to ignore build and local artifacts through both [`.gitignore`](.gitignore) and [`.databricksignore`](.databricksignore), including:

- `.databricks/`
- `.venv/`, `venv/`
- `node_modules/`
- `dist/`
- `.env`, `.env.*`


For Databricks App deploys, only source files should be synced; `.databricksignore` prevents local build/cache artifacts from being uploaded.

Notes:

- `notebooks/06_deploy_genie_space.ipynb` auto-provisions Genie via `POST /api/2.0/genie/spaces`.

Genie bootstrap behavior is automatic:

- Links both `bronze_*` raw tables and `gold_*` analytical views into Genie
- Discovers `gold_*` tables/views from your synthetic data schema
- Registers those tables as Genie data sources
- Seeds curated sample questions for prior-auth workflows
- Updates an existing space with the same title when possible, or creates one if none exists

## Required Databricks Resources

- Serverless SQL Warehouse
- Unity Catalog catalog/schema + a writable volume for PDF assets
- Unity Catalog permissions for the app service principal:
  - `USE CATALOG`
  - `USE SCHEMA`
  - `SELECT` on app tables
  - `READ VOLUME`, `WRITE VOLUME` on the configured volume

## Local Development

- Backend:
  - `python -m venv .venv && source .venv/bin/activate`
  - `pip install -r requirements.txt`
  - `export DATABRICKS_CONFIG_PROFILE=<your-databricks-profile>`
  - `export DATABRICKS_SQL_WAREHOUSE_HTTP_PATH=/sql/1.0/warehouses/<warehouse-id>`
  - `export UC_VOLUME_PATH=/Volumes/<catalog>/<schema>/<volume>`
  - `uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000`
- Frontend:
  - `cd frontend && npm install`
  - `npm run dev`
- Frontend dev server proxies `/api` to `http://localhost:8000`

## API Reference

- `GET /api/v1/health`
- `POST /api/process-form`
- `POST /api/process-form/start`
- `GET /api/process-form/status/{task_id}`
- `POST /api/process-form/confirm-upload`
- `POST /api/pdf/fill`
- `GET /api/pdf/download/{file_id}`
- `POST /api/analytics`
- `GET /api/analytics/metadata`

## Project Structure

```
prior-auth-provider/
  backend/
    app.py
    settings.py
    core/
    db/
    models/
    routes/
  frontend/
    src/
      api/
      app/
      components/
      pages/
  notebooks/
  app.yaml
  databricks.yml
  env.example
```
