# Cuayo Weather Data Platform

An end-to-end data platform for Indonesian weather: BMKG forecasts for 27 locations (15 cities across Indonesia plus Jabodetabek) are
collected every hour, loaded idempotently into PostgreSQL (Neon), and — in later milestones —
modelled with dbt, orchestrated with Dagster, and published as a live Evidence dashboard that
asks **how accurate BMKG's 3-day forecasts are**.

Status: **M0–M1 done** (collector + tests). See [PRD.md](PRD.md) for the full plan.

## Run it

```bash
uv sync                                   # Python deps
neon init --project-id <id> --org-id <id> # writes DATABASE_URL to .env.local (git-ignored)
uv run python -m ingestion.db             # apply migrations
uv run python -m ingestion.bmkg_forecast  # collect once
uv run pytest -q                          # tests; DB tests need TEST_DATABASE_URL (a Neon test branch)
```

## What's in place

- `ingestion/bmkg_forecast.py` — fetch → validate → idempotent insert → per-location run log.
  One location failing never stops the others; each location is one transaction.
- `migrations/001_init.sql` — `raw.bmkg_forecast`, `raw.quarantine`, `ops.ingestion_run`.
- Tests for retries (5xx, timeouts, 429 `Retry-After`), schema-change quarantine, mid-load
  failure rollback, and "run twice, add nothing".
- `.github/workflows/ingest.yml` (hourly at :17) and `ci.yml` (lint + tests on Postgres).

## Data sources

- **Sumber: BMKG** — *Prakiraan Cuaca* and *Gempabumi* data, Badan Meteorologi, Klimatologi,
  dan Geofisika, https://www.bmkg.go.id/ (forecast API:
  https://api.bmkg.go.id/publik/prakiraan-cuaca). Accessed from 2026-12-17 onward; each stored
  forecast records when it was fetched. BMKG data is used non-commercially, and republishing it
  requires BMKG's written permission (see PRD §3a).
- Historical weather (reanalysis): weather data by **Open-Meteo.com**, CC BY 4.0.
