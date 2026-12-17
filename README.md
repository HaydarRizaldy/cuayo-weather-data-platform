# Cuayo Weather Data Platform

An end-to-end data platform for Indonesian weather: BMKG forecasts for 27 locations (15 cities across Indonesia plus Jabodetabek) are
collected every hour, loaded idempotently into PostgreSQL (Neon), and — in later milestones —
modelled with dbt, orchestrated with Dagster, and published as a live Evidence dashboard that
asks **how accurate BMKG's 3-day forecasts are**.

Status: **M0–M6 done** — hourly BMKG collection, 1-year Open-Meteo backfill + daily updates, dbt models + 49 tests, Dagster jobs on GitHub Actions, CI that proves bad data is caught. See [PRD.md](PRD.md) for the full plan.

## Run it

```bash
uv sync                                   # Python deps
neon init --project-id <id> --org-id <id> # writes DATABASE_URL to .env.local (git-ignored)
uv run python -m ingestion.db             # apply migrations
uv run python -m ingestion.bmkg_forecast  # collect BMKG once
uv run python -m ingestion.openmeteo      # Open-Meteo (first run backfills 365 days)
uv run python -m transform build          # dbt: seeds, models, tests (DATABASE_URL)
uv run python -m transform --db DEV_DATABASE_URL build  # same, on a Neon dev branch
uv run dagster dev -m orchestration.definitions  # Dagster UI with the asset graph
./scripts/ci_dbt.sh                       # CI's dbt checks (needs an EMPTY database in DATABASE_URL)
uv run pytest -q                          # tests; DB tests need TEST_DATABASE_URL (a Neon test branch)
```

## What's in place

- `ingestion/bmkg_forecast.py` — fetch → validate → idempotent insert → per-location run log.
  One location failing never stops the others; each location is one transaction.
- `migrations/001_init.sql` — `raw.bmkg_forecast`, `raw.quarantine`, `ops.ingestion_run`.
- Tests for retries (5xx, timeouts, 429 `Retry-After`), schema-change quarantine, mid-load
  failure rollback, and "run twice, add nothing".
- `ingestion/openmeteo.py` — reanalysis by per-location watermark, upserted so revisions land.
- `ingestion/maintenance.py` — raw JSONB kept 90 days; typed tables keep everything.
- `dbt/` — staging → intermediate → marts: forecast snapshots, reanalysis, forecast accuracy
  (daily, by lead time), latest forecast, pipeline health; freshness on every source.
- `orchestration/definitions.py` — Dagster assets (Python + dbt), jobs and schedules.
- `scripts/` — CI checks: fixtures, incremental = full refresh, injected bad data must fail.
- `.github/workflows/`: `ingest.yml` (hourly at :17), `daily.yml` (01:37 UTC), `ci.yml` (lint + tests).

## Data sources

- **Sumber: BMKG** — *Prakiraan Cuaca* and *Gempabumi* data, Badan Meteorologi, Klimatologi,
  dan Geofisika, https://www.bmkg.go.id/ (forecast API:
  https://api.bmkg.go.id/publik/prakiraan-cuaca). Accessed from 2026-12-17 onward; each stored
  forecast records when it was fetched. BMKG data is used non-commercially, and republishing it
  requires BMKG's written permission (see PRD §3a).
- Historical weather (reanalysis): weather data by **Open-Meteo.com**, CC BY 4.0.
