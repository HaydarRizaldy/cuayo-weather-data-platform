# Cuayo Weather Data Platform

An end-to-end data platform for Indonesian weather: BMKG forecasts for 20 locations (12 across Jabodetabek, 8 other major cities) are
collected every hour, loaded idempotently into PostgreSQL (Neon), and — in later milestones —
modelled with dbt, orchestrated with Dagster, and published as a live Evidence dashboard that
asks **how accurate BMKG's 3-day forecasts are**.

Status: **M0–M7 + M9 done** — hourly BMKG forecasts and earthquakes, 1-year Open-Meteo backfill + daily updates, dbt models with 104 tests (100 data tests + 4 unit tests), Dagster on GitHub Actions, a private Evidence dashboard, and CI that proves 7 kinds of bad data are caught. See [PRD.md](PRD.md) for the full plan.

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
- `ingestion/earthquake.py` — BMKG earthquake feeds, one row per event across feeds and runs.
- `dashboard/` — Evidence (classic 40.1.8, pinned): accuracy (skill vs a "same as yesterday"
  baseline, forecast-vs-actual chart, per-place 95% ranges, humidity/wind/cloud, elevation
  check, error by hour of day and on a map, accuracy over time, what each BMKG weather category
  meant, forecast revisions), latest forecast, earthquakes (incl. publication delay, magnitude
  and depth), and "About the data" (glossary, how it's built, hourly collection gaps). Private for now (built as a GitHub artifact); reads with a marts-only role.
- `deploy/vercel/config.json` + `scripts/prepare_vercel_output.sh` — publish the built site to
  Vercel as prebuilt static output; off until `PUBLISH_DASHBOARD=true`
  ([docs/operations/deploy.md](docs/operations/deploy.md)).
- `scripts/` — CI checks: fixtures, incremental = full refresh, injected bad data must fail;
  `dashboard_env.py` for Evidence's connection.

```bash
cd dashboard && npm ci
eval "$(cd .. && uv run python scripts/dashboard_env.py READER_DATABASE_URL --export)"
npm run sources && npm run build   # static site in dashboard/build
```
- `.github/workflows/`: `ingest.yml` (hourly, cron-job.org only), `daily.yml` (01:37 UTC; ends with the dashboard build), `dashboard.yml`, `ci.yml` (lint + tests). The hourly and daily runs are triggered by cron-job.org, because GitHub's own scheduler dropped runs: see [docs/operations/scheduling.md](docs/operations/scheduling.md).

## Data sources

- **Sumber: BMKG** — *Prakiraan Cuaca* and *Gempabumi* data, Badan Meteorologi, Klimatologi,
  dan Geofisika, https://www.bmkg.go.id/ (forecast API:
  https://api.bmkg.go.id/publik/prakiraan-cuaca). Accessed from 2026-12-17 onward; each stored
  forecast records when it was fetched. Used non-commercially under BMKG's Open Data terms;
  values are kept exactly as published, and CUAYO's own analysis is labelled as derived.
  Compliance record: [docs/compliance/BMKG.md](docs/compliance/BMKG.md).
- Historical weather (reanalysis): weather data by **Open-Meteo.com**, CC BY 4.0.
