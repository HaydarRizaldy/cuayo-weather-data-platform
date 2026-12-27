# PRD: Cuayo Weather Data Platform (v2.2)

Status: live · M0–M7 + M9 done 2026-12-17; public dashboard at https://cuayo.vercel.app since 2026-12-21 (rebuilt daily) · M8 (case study) open · Neon tooling set up (§4a) · scheduling via cron-job.org (§12e) · analysis upgrades, redesign, ID / EN switch, place focus and glass UI done (§12f) · v2.2
Facts marked **(verified)** were checked against the live APIs on 2026-12-17. Items still marked **(open)** couldn't be checked automatically and are listed in §15.

---

## 1. Summary

An end-to-end data platform that collects BMKG weather forecasts every hour for 20 Indonesian locations (12 across Jabodetabek and 8 major cities; the list was 27 until 2026-12-17), plus historical actual weather from Open-Meteo and BMKG earthquake events. Data is loaded idempotently into PostgreSQL, modelled with dbt (raw → staging → marts), quality-checked with tests, run automatically on a schedule, and published as a live bilingual (ID / EN) dashboard at https://cuayo.vercel.app that answers:

> **How accurate are BMKG's 3-day forecasts, and how does accuracy fall with lead time?**

**Portfolio goal:** a reviewer can follow data from a public API to a live dashboard, and see how quality is enforced and how failures are handled.

## 2. Goals and non-goals

**Goals**
1. Scheduled, idempotent, incremental ingestion from public sources.
2. A dimensional model in Postgres, built and tested with dbt.
3. An automated test for every failure scenario in §8.
4. CI that proves the pipeline builds and tests pass on every pull request.
5. A live public dashboard (Evidence.dev on Vercel) and a portfolio case study, based on real accumulated data.
6. Earthquake events as a second, event-shaped data flow (M9).

**Non-goals (v1):** streaming, Spark/lakehouse, ML forecasting, other domains (BPS, IDX), user accounts/auth, Kubernetes.

## 3. Data sources

| | BMKG public forecast | Open-Meteo Historical | BMKG earthquakes (M9) |
|---|---|---|---|
| Endpoint | **`https://www.bmkg.go.id/publik/cuaca/{kode_wilayah_tingkat_iv}`** (BMKG docs; `{…}` = `adm4` village code). The older `api.bmkg.go.id/publik/prakiraan-cuaca?adm4=` 301-redirects here. Unknown codes return **404** **(verified)** | `archive-api.open-meteo.com/v1/archive` **(verified)** | `www.bmkg.go.id/publik/gempa` (latest), `/gempa/m5` (15 recent M5+), `/gempa/dirasakan` (15 recent felt); old `data.bmkg.go.id/DataMKG/TEWS/*.json` URLs redirect there **(verified)** |
| Content | ~20 steps, 3-hourly, ~2.75 days ahead. Per step: `datetime` (UTC), `local_datetime`, `analysis_date`, `t`, `hu`, `tcc`, `tp`, `weather` (+ `weather_desc`, `_en`), `ws`, `wd`/`wd_deg`/`wd_to`, `vs`/`vs_text` (often null) **(verified)** | Hourly `temperature_2m` (°C), `relative_humidity_2m` (%), `precipitation` (mm), `cloud_cover` (%), `wind_speed_10m` (km/h), `wind_direction_10m` (°), `weather_code` (WMO) **(verified)** | `Tanggal`, `Jam`, `DateTime` (UTC ISO), `Coordinates`, `Lintang`, `Bujur`, `Magnitude`, `Kedalaman`, `Wilayah`, `Potensi` (m5/latest), `Dirasakan` (felt/latest), `Shakemap` (latest) **(verified)** |
| Issue time | `analysis_date`, e.g. `2026-12-17T00:00:00`, no offset; treated as UTC (first step is `06:00Z` with `time_index "6-7"`) **(verified; UTC reading to confirm by publish-time observation)** | n/a | No event id: key is `(DateTime, Coordinates)` | Forecasts are updated **2 times a day** (BMKG docs). |
| History | **None**: starts the day we start collecting (first rows 2026-12-17) | Data available up to **yesterday** (not a 5-day lag); recent days are provisional and can be revised **(verified)** | Only the latest ~15 per feed; accumulate from M9 |
| Auth | None **(verified)** | None (non-commercial) **(verified)** | None **(verified)** |
| Limits | **60 requests/minute per IP** (BMKG docs). We send 27 requests per run at ~1/s. Responses are Cloudflare-cached (`s-maxage=60`). Note: GitHub-hosted runners share IPs with other users, so a 429 is possible even at our volume; handled by F2. | `X-RateLimit-Limit: 600` per 60 s **(verified)** | Assumed the same 60/min/IP |
| Attribution | Required wording **"Sumber: BMKG"**, plus the source title, access date, author (if available) and a direct link to the source (BMKG docs). See §3a. | CC BY 4.0 ("Weather data by Open-Meteo.com", with link) | Same BMKG rule |
| Units | `t` °C, `hu` %, `tcc` %, `tp` mm, `wd_deg` °, **`ws` km/h** (km/jam); visibility is **`vs_text`, in km**; `vs` is not the field to use (confirmed by the owner). **Measures can be missing:** on 2026-12-17, `tp` was absent for 10 of 15 locations (even with \"Hujan Ringan\"); missing = unknown → null, never 0. Only `datetime`, `local_datetime`, `analysis_date` and `t` are required | as above | `Kedalaman` in km, `Magnitude` as text |

## 3a. BMKG terms: compliance (updated 2026-12-17)

**Full record: [`docs/compliance/BMKG.md`](docs/compliance/BMKG.md)**: basis, endpoints, obligations, how each is implemented and tested, change log.

**Basis (A review of BMKG's Open Data documentation and Terms of Use):** automated machine-to-machine access through the official Open Data endpoints is permitted; our `publik/cuaca/{kode_wilayah_tingkat_iv}` endpoint is documented on the *Data Prakiraan Cuaca* page; access must respect request limits and not overload BMKG; **no separate written permission is required within the documented Open Data scope**; **attribution (§9.1) and data integrity (§9.4) remain mandatory.** (This supersedes the v1.0–v1.8 assumption that republication needed written permission.)

**Maintained obligations:**
1. ≤ 60 requests/minute/IP with conservative throttling: collector capped at **45 attempts/min, retries included**, plus ≤ 9 earthquake requests per run (worst case 54).
2. "Sumber: BMKG" on every page/README that shows BMKG data.
3. Source title, access date and direct source URL.
4. Original BMKG data clearly distinct from CUAYO's derived results (page labels; derived columns marked).
5. Data integrity: values stored exactly as published (`numeric`, migration 005), never rounded, corrected or gap-filled; missing stays missing.

**Attribution format:**

> Sumber: BMKG, *Prakiraan Cuaca*, Badan Meteorologi, Klimatologi, dan Geofisika, diakses <access date>, https://www.bmkg.go.id/publik/cuaca/

Earthquake pages: *Gempabumi*, https://www.bmkg.go.id/publik/gempa. Derived pages add: "Analysis on this page is by CUAYO, derived from BMKG data; it is not an official BMKG product."

**Public deliverables** (repo, dashboard, case study) are no longer gated on permission; each needs the owner's go-ahead and must keep the attribution and labels. Re-check the basis if use becomes commercial, data is redistributed in bulk, undocumented endpoints are used, or BMKG's terms change.

**Honesty caveat:** Open-Meteo's archive is **reanalysis** (a model's best estimate of the weather that happened), not station readings. The dashboard and case study say "forecast vs reanalysis", never "vs ground truth".

**Locations: 20 active (from 2026-12-17):** representative of where people check weather apps: Jabodetabek first, nationwide coverage kept. Every code checked against the live API. Stored in `dbt/seeds/locations.csv` (`adm4`, name, city, province, region, timezone, lat, lon, `in_national`, `in_jabodetabek`, `is_active`, `monitored_from`, `monitored_until`).

*Jabodetabek (12, 60%)*

| # | Target area | Village (BMKG code) |
|---|---|---|
| 1 | Jakarta Pusat: Menteng / Tanah Abang | Menteng `31.71.06.1001` |
| 2 | Jakarta Selatan: Kebayoran Baru / Cilandak | Melawai (Blok M), Kebayoran Baru `31.74.07.1001` |
| 3 | Jakarta Barat: Kebon Jeruk / Kembangan | Kebon Jeruk `31.73.05.1001` |
| 4 | Jakarta Timur: Cakung / Duren Sawit | Duren Sawit `31.75.07.1001` |
| 5 | Jakarta Utara: Kelapa Gading / Penjaringan | Penjaringan `31.72.01.1001` *(retained)* |
| 6 | Kota Tangerang: Tangerang / Karawaci | Sukarasa, Kec. Tangerang `36.71.01.1001` *(retained)* |
| 7 | Kota Tangerang Selatan: Serpong / Ciputat | Ciater, Serpong `36.74.01.1001` *(retained)* |
| 8 | Kota Bekasi: Bekasi Selatan / Bekasi Barat | Pekayonjaya, Bekasi Selatan `32.75.04.1001` |
| 9 | Kabupaten Bekasi: Cikarang | Cikarangkota, Cikarang Utara `32.16.09.2001` |
| 10 | Kota Depok: Beji / Margonda | Kemiri Muka (on Jl. Margonda), Beji `32.76.06.1004` |
| 11 | Kota Bogor: Bogor Tengah | Gudang, Bogor Tengah `32.71.03.1001` |
| 12 | Kabupaten Bogor: Cibinong | Pondok Rajeg, Cibinong `32.01.01.1001` *(retained)* |

*Other major cities (8, 40%)*

| # | City | Village (BMKG code) | Zone |
|---|---|---|---|
| 13 | Bandung | Braga, Sumur Bandung `32.73.19.1001` | WIB |
| 14 | Surabaya | Embong Kaliasin, Genteng (CBD) `35.78.07.1001` | WIB |
| 15 | Medan | Pasar Baru, Medan Kota `12.71.01.1001` *(retained)* | WIB |
| 16 | Semarang | Miroto, Semarang Tengah `33.74.01.1001` | WIB |
| 17 | Yogyakarta | Kricak, Tegalrejo `34.71.01.1001` *(retained)* | WIB |
| 18 | Denpasar | Dangin Puri Kelod (city centre) `51.71.02.2001` | WITA |
| 19 | Makassar | Bontorannu, Mariso `73.71.01.1001` *(retained)* | WITA |
| 20 | Palembang | 35 Ilir, Ilir Barat II `16.71.01.1001` *(retained)* | WIB |

Choices: Duren Sawit rather than Cakung (Cakung's first village is named "Jatinegara", easily confused with Jatinegara district); Kemiri Muka as the Beji village on Margonda; central districts for Bandung, Surabaya, Semarang and Denpasar instead of the previous edge/island villages.

**Retired 2026-12-17 (19, kept with `is_active = false` and `monitored_until`):** Kemayoran, Tebet Timur, Cengkareng Barat, Pisangan Baru, Bekasijaya, Sagara Makmur, Sukmajaya, Batu Tulis, Balaraja (Kab. Tangerang, not in the list), Karang Pilang (Surabaya edge), Serangan (Denpasar island village), Padang, Pontianak, Balikpapan, Banjarmasin, Manado, Kupang, Ambon, Jayapura. **No rows deleted:** their ~1 day of forecasts and 1 year of reanalysis stay, and their seed rows keep every relationship test valid. Collection and the dashboard use active locations only.

**Operational notes from the change:** (1) adding columns to the seed needs `python -m transform seed --full-refresh` once per database (a plain `dbt build` fails to load it); (2) classic Evidence hangs rather than fails on a broken source query, so CI and the daily build now run `scripts/check_dashboard_sources.py` first and time-limit Evidence.

**Coverage trade-off:** no WIT location remains active (Ambon, Jayapura retired); WITA only via Makassar and Denpasar. Timezone correctness stays covered by unit tests, `dim_datetime` checks and the retired villages' history.

Village codes in Ambon use the `20xx` series (e.g. `81.71.02.2001`), not `10xx`; some district codes don't exist (e.g. Depok `32.76.01`, `32.76.02`), so every code is checked against the API before it's added.

## 4. Architecture

```
BMKG forecast ─┐                          ┌─ dbt: staging → intermediate → marts ─┐
Open-Meteo ────┼─ Python ingestion ─▶ Postgres raw/ops ─▶                       ├─▶ Evidence.dev ─▶ Vercel (live link)
BMKG quakes ───┘  (validate, load)     (Neon free tier)                         │   rebuilt daily
         ▲                                                     dbt tests + source freshness
         └───────── Dagster assets & schedules ◀── GitHub Actions cron ─────────┘
CI (pull requests): ruff → pytest (recorded + broken responses) → migrate → dbt build on a test Postgres
```

- **Database:** Neon Postgres, free tier. Separate roles: `ingest` (write raw/ops), `transform` (dbt), `reader` (read-only marts, used by Evidence).
- **Scheduling:** GitHub Actions cron runs the Dagster job (free for public repos).
- **Local:** no Docker on the dev machine, so local work and tests use a Neon **`test` branch** (`TEST_DATABASE_URL` in `.env.local`, which `neon init` writes and git ignores). Production data lives on the `production` branch. CI uses a throwaway Postgres service container. Dagster UI and Evidence run directly with `uv` / `npm`.
- **Dashboard:** Evidence project in `dashboard/`, built in GitHub Actions after each daily ingest using the `reader` role, deployed to Vercel as a static site. Data is public, so it's fine to embed in the build.

**Gotchas designed around:** GitHub cron can start minutes late (the pipeline doesn't depend on exact times); GitHub disables scheduled workflows in public repos after 60 days without activity (caught by the freshness check, F7).

## 4a. Neon setup and working conventions

**Project:** `cuayo-weather-data-platform`, Neon free tier. Only Postgres is used, with no Neon Auth, Object Storage, Functions, AI Gateway or Realtime (none fit this project; see §2 non-goals). No `neon.ts`: it declares those services, and this repo needs none (`neon init --no-config`).

**Branches**

| Branch | Holds | Used by |
|---|---|---|
| `production` | Real collected data | Hourly collector (GitHub Actions), dbt, Evidence |
| `test` | Throwaway; tests truncate tables | Local `pytest` (`TEST_DATABASE_URL`) |
| `dev-<feature>` (from M2) | Copy-on-write copy of production for a schema change | `neon checkout dev-<feature> --create`, then `neon diff` to review schema changes before merging |

CI does not touch Neon; it uses a Postgres service container.

**Local files (both git-ignored)**
- `.neon`: link file: org, project, current branch. No secrets.
- `.env.local`: written by `neon init` / `neon checkout`: `DATABASE_URL` (pooled), `DATABASE_URL_UNPOOLED`, `NEON_BRANCH`, `NEON_BRANCH_ID`, `NEON_FUNCTION_HOST_SUFFIX`, plus our `TEST_DATABASE_URL`. Never printed or committed.

**Connections:** app traffic (collector, dbt, Evidence) uses the **pooled** `DATABASE_URL`. Migrations should use `DATABASE_URL_UNPOOLED` (a direct connection is safer for DDL); the M1 migration ran on the pooled URL without issue; switch in M2.

## 5. Data model

All timestamps stored in **UTC**. BMKG local times (WIB/WITA/WIT) are converted per location timezone, with a test per zone.

**`raw` schema** (append-only, written only by ingestion)

| Table | Key / idempotency | Notes |
|---|---|---|
| `raw.bmkg_forecast` | unique `(adm4, analysis_date, payload_sha256)`: BMKG serves a different time slice each hour under the same issue time (§11), so each hourly payload is a new row; identical re-fetches are skipped | Full JSON payload, `first_seen_at`, `http_status`, `run_id` |
| `raw.openmeteo_hourly` | unique `(location_id, valid_date, payload_sha256)` | One payload per location per day |
| `raw.bmkg_earthquake` | unique `(event_datetime, coordinates)` | M9 |
| `raw.quarantine` | `id` | Payloads that failed validation, with error and source; never loaded further |

**`ops` schema:** `ops.ingestion_run`: one row per source × location per run: run id, start/end, status (`success` / `unchanged` / `quarantined` / `failed`), rows inserted, attempts, error. A run is "partial" when some locations failed; the job exits non-zero only if **all** failed.

**dbt project** (`dbt/`, built 2026-12-17; schemas `seeds`, `staging`, `intermediate`, `marts`):

| Layer | Model | Grain | Materialization | Notes |
|---|---|---|---|---|
| seed | `locations` | location | table | The 27 villages with set flags |
| staging | `stg_bmkg__forecast_step` | location × issued_at × valid_at | view | Typed, renamed; `lead_hours = valid_at − issued_at` |
| staging | `stg_openmeteo__hourly` | location × valid_at | view | |
| staging | `stg_openmeteo__grid` | location | view | From the newest stored Open-Meteo response: the elevation Open-Meteo downscaled to (90 m terrain model at the requested point) and the grid cell centre (§12f) |
| staging | `stg_ops__ingestion_run` | run × location | view | |
| intermediate | `int_forecast_vs_actual` | location × issued_at × valid_at | view | Forecast joined to reanalysis at the same hour; lead bucket; temperature, humidity, wind-speed and cloud-cover errors; persistence baseline (§12f); rain flags |
| marts | `dim_location` | location | table | Adds `elevation_m` from `stg_openmeteo__grid` |
| marts | `dim_weather_condition` | BMKG weather code | table | Built from codes seen in the data (no hand-written list); `is_rain` = rain/thunder/drizzle category |
| marts | `dim_datetime` | UTC hour | table | WIB/WITA/WIT clock times |
| marts | `fct_forecast_snapshot` | location × issued_at × valid_at | **view** | Every forecast version. A view, not a table: `raw.bmkg_forecast_step` already stores it durably and a copy would double the largest dataset against the free-tier limit (§11) |
| marts | `fct_weather_actual` | location × valid_at | **incremental** (delete+insert on `updated_at`) | Revisions flow through |
| marts | `fct_forecast_accuracy` | location × issued_at × valid_at | view | Row-level pairs |
| marts | `mart_accuracy_daily` | location × local date × lead bucket | **incremental** (re-computes last 10 days) | Temperature MAE / bias / RMSE; skill sums vs persistence; humidity, wind, cloud MAE / bias with their own counts; rain hits, misses, false alarms, correct negatives. `on_schema_change='fail'`: new columns need a one-off `--full-refresh` |
| marts | `mart_forecast_vs_actual_hourly` | location × valid_at | table | Last 7 days of reanalysis: reanalysis temperature, BMKG's newest forecast from the 0–24 h and 24–48 h buckets, persistence. Feeds the forecast-vs-actual chart |
| marts | `mart_accuracy_by_hour` | location × local hour × lead bucket | table | Temperature error sums by local clock hour (§12f round 2) |
| marts | `mart_rain_by_category` | BMKG weather category × lead bucket | table | Pairs, known, rained (≥ 0.2 mm / 3 h), mean / max rain; unknown never counted (singular test) |
| marts | `mart_forecast_revisions` | location × valid hour (≥ 2 issues) | table | Oldest vs newest issue, spread, each one's absolute error |
| marts | `mart_collection_hourly` | hourly source × UTC hour | view | Zero-filled from first to latest BMKG run, so missed schedule slots show as gaps |
| marts | `mart_latest_forecast` | location × upcoming hour | view | Newest issue time, newest slice |
| marts | `mart_pipeline_health` | source × day (WIB) | view | Run outcomes + BMKG rainfall completeness |
| marts (M9) | `fct_earthquake` | event | table | Local times, possible-duplicate flag, `seen_after_minutes` (first seen − origin time, only for quakes after collection began; upper bound, hourly polling) |

**Analysis definitions** (dbt `vars` + `_marts.yml`): errors are forecast − actual; **forecast rain** = BMKG's rain/thunder/drizzle category (not `tp`, which is missing ~36% of the time); **actual rain** = ≥ 0.2 mm over the 3 hours ending at the forecast time; lead buckets 0–24 / 24–48 / 48–72 h; daily accuracy uses each location's local date. **Persistence baseline** = reanalysis temperature at the same clock hour on the last full day before issue (`valid_at − 24 h × ceil(lead/24)`, at least 24 h), so it uses only what existed at issue time; **skill** = 1 − MAE(BMKG) / MAE(persistence) over pairs that have both, computed from sums so any grouping is exact. **Per-place uncertainty** = 95% interval of the MAE (1.96 × standard error of the absolute errors, using sum of squares = RMSE² × n); places are ranked only at ≥ 100 scored hours.

Forecast and reanalysis join only at matching hours (inner join). Forecast hours without reanalysis yet (the future, or yesterday's lag) are left out, never filled in.

ERD and dbt-docs lineage go in `docs/`.

## 6. Idempotency and incremental loading

- **BMKG forecast:** the API has no "changed since", so each run fetches the current forecast for every location; `INSERT … ON CONFLICT DO NOTHING` stores an unchanged forecast once. **Running the same job twice adds zero rows** (acceptance test).
- **Open-Meteo:** per-location watermark (latest hour loaded). Each run fetches from watermark − 7 days to yesterday and upserts, changing only rows whose values differ (`updated_at` shows revisions). Hours where Open-Meteo returns all nulls are skipped.
- **Earthquakes:** fetch the recent-events feeds each run; dedupe on the event key.
- **dbt:** facts are `incremental` with `unique_key` merge. A full refresh must produce identical row counts and checksums to incremental runs (acceptance test).
- **Transactions:** one transaction per location load, never half-loaded.

## 7. Orchestration (Dagster)

| Asset | Schedule | Notes |
|---|---|---|
| `bmkg_forecast_raw` | **hourly at :17** (odd minute: GitHub's scheduler is busiest at :00) | 20 requests per run (limit: 60/min/IP). BMKG updates **twice a day**, so most hourly runs find nothing new (stored once, logged as `unchanged`); hourly polling pins each new version's publish time to within an hour via `first_seen_at`. Once a week of data shows the publish times, narrow to ~4 runs/day around them to save GitHub minutes and Neon compute. |
| `openmeteo_hourly` | **daily 01:37 UTC** (08:37 WIB), with `raw_retention` (`daily_job`) | Watermark-based, not partitioned (see below). Daily runs fetch ~8 days per location (cost ~1 each) |
| `bmkg_earthquake_raw` | every 1 h (M9) | |
| `dbt_models` (`dagster-dbt`) | in `daily_job`, after `openmeteo_hourly` | `dbt build` = seeds + models + 49 tests. dbt sources are mapped to the Python assets that fill them, so the Dagster graph shows BMKG / Open-Meteo → staging → marts |
| `evidence_build` | daily after dbt | Last job of `daily.yml` (`dashboard.yml` via `workflow_call`); private artifact until a deploy is added |

Retries: per request, 3 attempts with exponential backoff and jitter (`ingestion.http`); per asset, a Dagster `RetryPolicy` (2 retries, 60 s exponential, full jitter) for a run that fails as a whole. A failing location is logged and the rest continue; the asset raises `Failure` (run goes red) only when **every** location failed.

**How it runs (built 2026-12-17):** assets live in `orchestration/definitions.py` and wrap the `ingestion` modules. GitHub Actions runs the jobs: `ingest.yml` runs `dagster job execute -j bmkg_forecast_job` hourly at :17; `daily.yml` runs `daily_job` (Open-Meteo + retention) at 01:37 UTC, then the dashboard build. **Since 2026-12-18 the trigger is cron-job.org calling `workflow_dispatch`**, because GitHub's scheduler dropped most runs (§12e, `docs/operations/scheduling.md`). The Dagster schedules declare the same cadence. Each Actions run uses an ephemeral Dagster instance, so **`ops.ingestion_run` is the durable run log**; Dagster's own run history is only kept locally (`uv run dagster dev -m orchestration.definitions`). Storing Dagster's event log in Neon was rejected: it would add steady storage growth against the free-tier limit for little value.

**Watermark instead of daily partitions (changed from v1.0):** Open-Meteo is loaded per location from its own watermark − 7 days to yesterday, upserted, one transaction per location. That gives the same guarantees partitions would (re-run only what's missing, F6) with one request per location instead of one per location-day, and the first backfill is a single call per location.

## 8. Failure scenarios (each has an automated test)

| # | Scenario | Expected behaviour | Test |
|---|---|---|---|
| F1 | API timeout / 5xx | Retry ×3, then mark that location failed; others load | pytest, mocked 503/timeout |
| F2 | Rate limited (429) | Back off, honour `Retry-After` | pytest, mocked 429 |
| F3 | Response schema changes | Validation fails → `raw.quarantine`; nothing reaches staging; run flagged | pytest, broken fixture |
| F4 | Bad values: unknown village, temperature 999, humidity 150, valid time 30 days before issue, negative rainfall | dbt tests fail the build (`accepted_range`, `relationships`, `unique_combination_of_columns`, `not_null`) | `scripts/inject_bad_rows.py` in CI: `dbt test` must fail on **exactly** the 5 expected tests, each with status `fail` (an `error` doesn't count as caught); `scripts/check_bad_data.py` |
| F5 | DB insert fails midway | Transaction rolls back; re-run loads cleanly, no duplicates | pytest, error after N rows |
| F6 | Job killed midway | Each location commits on its own; a re-run reloads only what's missing and leaves finished locations unchanged | `test_f6_killed_run_is_safe_to_rerun` (pytest, Neon test branch) |
| F7 | Pipeline silently stops (e.g. 60-day cron disable) | dbt source freshness: no successful BMKG run in `ops.ingestion_run` for 3 h → error; no new BMKG issue time for 18 h → warn, 24 h → error; Open-Meteo > 48 h behind → warn, 72 h → error | `dbt source freshness` step in `daily.yml` |
| F8 | Same job run twice | Zero new rows | pytest |

The case study shows real logs from F1, F3 and F4.

## 9. Repository structure

```
cuayo-weather-data-platform/
├─ README.md                 architecture, setup, decisions, screenshots
├─ PRD.md                    this file
├─ .neon / .env.local        Neon link + connection strings (git-ignored, see §4a)
├─ pyproject.toml            uv-managed: ruff, pytest, pydantic, httpx, dagster, dagster-dbt, dbt-postgres
├─ migrations/               raw + ops DDL (numbered plain SQL)
├─ ingestion/                clients/{bmkg,openmeteo,earthquake}.py · models.py (pydantic) · load.py
├─ orchestration/            definitions.py · assets.py · schedules.py · resources.py
├─ dbt/                      models/{staging,intermediate,marts} · seeds/{locations,weather_codes}.csv · tests/ · macros/
├─ dashboard/                Evidence project (pages/*.md, sources/)
├─ tests/                    fixtures/{recorded,broken}/ · test_ingestion.py · test_idempotency.py · test_failures.py
├─ docs/                     architecture.png · erd.png · case-study screenshots
└─ .github/workflows/        ci.yml (PRs) · ingest.yml (cron) · dashboard.yml (daily build + deploy)
```

## 10. CI/CD

- **`ci.yml`** (every PR and push to main): ruff → pytest (28 tests, F1–F8) → `scripts/ci_dbt.sh` on a Postgres service: load fixtures → `dbt build` → build again + `check_incremental.py` (incremental = full refresh) → inject bad rows, `dbt test` must fail on the expected tests → `dbt docs generate` (uploaded as an artifact).
- **`ingest.yml`** (hourly :17): migrations → Dagster `bmkg_forecast_job`. **`daily.yml`** (01:37 UTC): migrations → Dagster `daily_job` (Open-Meteo → dbt build → retention) → `dbt source freshness`; dbt artifacts uploaded.
- **`dashboard.yml`** (daily, after ingest): Evidence build with the `reader` role → deploy to Vercel.
- Secrets: Neon `production` connection string(s) as GitHub secrets (`DATABASE_URL`; per-role strings from M7), Vercel token. BMKG and Open-Meteo need no API keys **(verified)**.

## 11. Storage (measured 2026-12-17)

**Observed on the first two runs:** within one `analysis_date`, BMKG serves a **different 3-hourly slice each hour**: the run at 07:04 UTC returned steps at 06, 09, 12 … UTC; the run at 07:16 UTC (after the hour turned in BMKG's view) returned 08, 11, 14 … UTC, with no overlapping times. So each hourly fetch is genuinely new data (together they approximate an hourly forecast), and the hash dedup correctly stores each one. Hourly polling is therefore kept for data value, not only for publish-time measurement.

**Consequence:** a stored payload is ~2 KB, so with 27 locations raw grows ~27 × 24 × 2 KB ≈ **1.3 MB/day ≈ 470 MB/year**, plus dbt tables. Neon's free plan gives ~0.5 GB per project, so raw JSONB alone would hit the limit in **under a year**, so the M2 fix below is required, not optional. **M2 fix:** parse each payload into a compact typed table (`raw.bmkg_forecast_step`, one row per location × analysis_date × valid_at, ~100 bytes/row) and keep the JSONB payloads for **90 days** only (enough to re-parse after a bug). Earthquake and Open-Meteo volumes are negligible.

## 12. Milestones and schedule

| Session | Milestones | Acceptance check | Status |
|---|---|---|---|
| 1 | M0 repo + Neon + migrations; M1 API verification + BMKG collector | Verified facts in §3; collector writes to production; F1, F2, F3, F5, F8 tests pass | **Done 2026-12-17**; hourly schedule live on GitHub Actions |
| 2 | M2 typed forecast table + 90-day raw retention, Open-Meteo backfill + watermark; M3 Dagster assets, jobs, schedules run by GitHub Actions | Backfill for all 27 locations; F6 passes; Dagster jobs run in Actions | **Done 2026-12-17**, see §12a |
| 3 | M4 dbt staging + marts; M5 data tests + freshness; M6 CI complete + dbt docs | `dbt build` passes; full refresh = incremental; F4, F7 pass; CI fails on purpose on bad rows | **Done 2026-12-17**, see §12b |
| 4 | Priority 1: integrity fixes R1–R4 → M7 Evidence dashboard (private) → M9 earthquakes → final validation | R1–R4 resolved with tests; dashboard builds in CI and daily (private artifact); earthquake dedup tests pass; full suite green | **Done 2026-12-17**, see §12c and §16 |
| 7 | M8 README, diagrams, draft case study on the portfolio site | Reviewer runs it locally in < 10 min | |
| ~4 weeks after collection starts | Publish the accuracy finding in the case study | ≥ 4 weeks of forecast-vs-reanalysis pairs | |

First forecast-vs-reanalysis pairs exist ~3–4 days after collection starts (forecast horizon + 1-day reanalysis delay).

## 12a. Session 2 results (2026-12-17)

- **Migration 002:** `raw.bmkg_forecast_step` (typed copy of every forecast step), `raw.openmeteo_response`, `raw.openmeteo_hourly`; `ops.ingestion_run` gains a `skipped` status. Migrations now run over `DATABASE_URL_UNPOOLED`.
- **Backfill:** 236,520 hourly reanalysis rows = 27 locations × 365 days (2025-12-17 → 2026-12-16), in 2 min 47 s. Re-parse of the forecasts collected so far: 787 typed steps.
- **First data observation:** BMKG omitted rainfall (`tp`) in **36%** of forecast steps so far, worth a data-quality panel and a dbt test on the null rate.
- **Bug found by the F6 test and fixed:** connections were not autocommit, so a read before a write opened an implicit transaction and each location's "transaction" became a savepoint that only committed when the connection closed, so a killed run would have lost everything. Connections are now autocommit, with explicit `conn.transaction()` blocks per location.
- **Tests:** 28 passing (retries, 429, quarantine, rollback, idempotency, re-published forecasts, missing measures, Open-Meteo window/parse/revisions, F6 killed run, retention, Dagster wiring).
- **Database size:** 48 MB after the backfill (raw Open-Meteo JSON ~11 MB, pruned after 90 days).

## 12b. Session 3 results (2026-12-17)

- **dbt project:** 1 seed, 3 staging, 1 intermediate, 9 mart models; **49 seeds/models/tests**, all passing on production data. Custom generic tests (`unique_combination_of_columns`, `accepted_range`, `null_rate_below`), with no dbt packages, so builds need no network.
- **Built on a Neon branch first:** `dev-dbt` (copy-on-write copy of production) for development; production only after it passed.
- **Incremental = full refresh:** checked on production-size data (236,520 reanalysis rows) and in CI with real forecast/actual pairs; row counts and content hashes match.
- **Bug found and fixed:** `mart_accuracy_daily`'s incremental filter compared against `max(valid_date)` of an empty table (null), which would have kept the table empty forever. Now `coalesce`d.
- **Bad-data CI step:** 5 injected contract violations, each caught by its own test with status `fail`.
- **Freshness:** all three sources pass on production.
- **Dagster:** `daily_job` = Open-Meteo → dbt build → retention, verified end to end on the dev branch. Graph lineage: BMKG / Open-Meteo assets → dbt sources → staging → marts.
- **Accuracy data:** the first forecast/reanalysis pairs appear once reanalysis covers today's forecast hours (from tomorrow's daily run).

## 12c. Session 4 results (2026-12-17)

**Order:** integrity fixes first, then dashboard, then earthquakes, then validation. No architectural changes beyond the two noted below; storage impact negligible (views, tests, small tables).

**Dashboard (M7):** classic open-source **Evidence 40.1.8** (MIT). Evidence's official template now targets the hosted Evidence Studio; the classic static build was chosen to keep the PRD plan (no account, data stays in our database, Vercel later). It is unmaintained since Feb 2026, so all supporting packages are pinned (`dashboard/package.json`, `.npmrc legacy-peer-deps`).
- Pages: overview (data status, caveats), accuracy (by lead time, place, rain with unknowns counted), latest forecast, data quality (runs, BMKG rainfall missing rate, match coverage), earthquakes. BMKG attribution on every page in the §3a format.
- Reads through **`cuayo_reader`** (migration 003): `SELECT` on `marts` only, verified denied on raw data, inserts and DDL. (A first attempt with `neon roles create` without `--access` made the role a `neon_superuser` member; it was deleted unused and recreated in SQL.)
- **Private only:** CI builds it from fixtures; `dashboard.yml` builds it daily from production as a GitHub artifact (repo members). No public deploy yet (originally gated on BMKG permission; since 2026-12-17 a decision for the owner; see §3a).
- Trust fixes found by checking rendered pages: humidity auto-formatted as a percentage (showed 7,700%); dates shifted a day by browser timezone handling (all dates/times now formatted in Postgres with explicit zones); bar chart sorted by value instead of lead time; small samples looked authoritative (warning below 200 scored hours); Carto map tiles now need an API key (OpenStreetMap tiles, attributed); BMKG's `Potensi` field isn't always a tsunami assessment (relabelled).
- Classic Evidence can't write an empty query result: sources that can be empty return one row marked `_placeholder = true`, which every page query filters out.

**Earthquakes (M9):** three feeds (latest, M5+, felt) hourly; one row per event keyed by origin time + coordinates (BMKG has no id); feed-only fields merged; `feeds[]` kept; broken feed quarantined. First run: 29 events from 31 feed entries (feeds overlap). `fct_earthquake` flags possible duplicates (another event within 2 min / 100 km) rather than merging them; 0 so far.

**Other fixes:** migrations used `.env.local`'s production direct URL even when `DATABASE_URL` pointed at another branch; now only when it's the same database (regression test). dbt gets connection retries + keepalives after a Neon compute restart dropped a connection mid-build (`SSL SYSCALL error: EOF detected`).

## 12d. Operations: Actions minutes and monitoring (2026-12-17)

**GitHub Actions budget.** The repo is private (BMKG gate), so it has 2,000 free minutes a month, and each job is billed in whole minutes. Measured before this change: hourly ingest ~1.2–1.7 min (billed 2) → ~1,490 min/month, daily ~3, dashboard ~2, CI ~2 jobs × 2–3 per push, too close to the cap.
- The hourly step spent ~68 s collecting 27 locations one by one (1.1 s pause + BMKG request + several Neon round trips from GitHub's US runners each), plus a dbt parse it never used.
- **Fix:** 5 locations at a time, each worker on its **own connection** (every location is still its own transaction, F5); request starts capped at **50 per rolling minute** by `RateLimiter` (BMKG allows 60/IP; GitHub runners share IPs); `CUAYO_SKIP_DBT=1` keeps the hourly job from parsing dbt; uv cache on all workflows. Locally: 27 locations in ~4 s (was ~68 s on Actions). Target: hourly job < 60 s → billed 1 min → ~745 min/month.
- Tests: rate-limiter window; parallel run = sequential semantics (each location once, run-twice adds nothing, a failing location doesn't stop others).
- Not done (not chosen): making the repo public (unlimited minutes); it would need synthetic BMKG fixtures first.

**Monitoring while data builds up.** Failures already email. Quiet signals didn't, so `daily.yml` now ends with `scripts/status_report.py`: a summary on the run page (forecast hours, scored / awaiting / missing reanalysis, BMKG rainfall missing rate, earthquakes, accuracy so far by lead bucket, collection problems, dbt warnings) and `::warning::` annotations when: BMKG rainfall missing > 60% (last 24 h), any reanalysis gap (`missing_actual` > 0), any dbt test/freshness warn or fail, any failed/quarantined location runs in the last 2 days.

**First catch (2026-12-17):** BMKG rainfall missing rose to **61%**. Cause verified in the raw payloads: the **12:00 UTC issue has no `tp` key at all** (966 of 966 steps in the last 6 h), while the 00:00 UTC issue had it for about half its steps. A BMKG-side change or pattern, not a pipeline fault; stored as unknown, never 0; rain accuracy uses BMKG's weather category, so scoring is unaffected. The dbt null-rate warning will now fire on daily builds. This is expected, and a reason to keep watching.

## 12e. Scheduling: GitHub's scheduler dropped runs (2026-12-18)

**Finding.** On the night of 17→18 Dec the hourly `ingest` workflow had fired on its own schedule **once** (14:28 UTC) since the repo was created (07:15 UTC); every later slot (15:17 … 19:17) was silently dropped, and earlier hours were covered only by manual runs. `ops.ingestion_run` showed no collection after 15:xx UTC. A dropped schedule leaves no failed run, so nothing emailed; the daily 01:37 UTC run (first accuracy scoring) was at the same risk. Data impact was small (BMKG issues 2×/day and the 12:00 UTC issue had been captured at 14:28; a manual run at 19:34 UTC closed the gap), but hourly slices for those hours are lost.

**Fix: cron-job.org.**
- cron-job.org (free) calls GitHub's `workflow_dispatch` API: `ingest.yml` hourly at :17, `daily.yml` at 01:37 UTC, with a fine-grained token limited to this repo, **Actions: read & write** only. Setup steps: `docs/operations/scheduling.md`.
- `daily.yml` keeps a GitHub `schedule` only as a **backup at 03:37 UTC**: a guard job skips the run if a `workflow_dispatch` daily run already happened that UTC day, and warns when it has to step in.
- `dashboard.yml` no longer has its own schedule; it is the last job of `daily.yml` (`workflow_call`), so one trigger covers both.
- `scripts/status_report.py` lists UTC hours in the last 24 h without a BMKG collection (warning) and **fails the daily run (exit 1, so GitHub emails) when the newest collection is > 2 h old**.
- **Confirmed 2026-12-18:** cron-job.org started `ingest` on time 10 hours in a row (runs begin ~:01; the job is set to :00, which is fine for API-triggered runs). GitHub's own schedule fired once more (05:31 UTC), doubling a run, so the `schedule:` was removed from `ingest.yml`.

## 12f. Analysis upgrades and dashboard redesign (2026-12-18)

**Why.** A design review challenged the first dashboard: a raw MAE (0.77 °C) has no reference point; ranking 20 places on 5–22 scored hours each is mostly noise; "BMKG runs cool" could be a height mismatch rather than BMKG's error; only temperature and rain were scored although humidity, wind and cloud are stored on both sides; and there was no view of forecast vs what happened. Five changes followed.

| # | Change | Where |
|---|---|---|
| 1 | **Skill vs a naive baseline** (persistence, §5 definitions) as the headline | `int_forecast_vs_actual`, `mart_accuracy_daily` (sums), Overview + Accuracy |
| 2 | **Forecast vs what happened** chart per place, last 7 days | `mart_forecast_vs_actual_hourly`, Accuracy |
| 3 | **Elevation check** for the cool bias | `stg_openmeteo__grid` → `dim_location.elevation_m`, Accuracy scatter + correlation |
| 4 | **95% intervals and a 100-hour minimum** before places are ranked; unranked places listed alphabetically | Accuracy |
| 5 | **Humidity, wind speed and cloud cover** MAE / bias | `int_forecast_vs_actual`, `mart_accuracy_daily`, Accuracy |

**Built and verified on `dev-dbt`** (reset from production 2026-12-18 11:43 UTC): `dbt build --full-refresh` 113 nodes, PASS 112, WARN 1 (the known BMKG rainfall null rate), ERROR 0: 90 data tests + 4 unit tests, including a new unit test that persistence never uses an hour after the issue time. Dashboard built from `dev-dbt` and rendered headless (Overview, Accuracy): no console errors. ruff clean; pytest 46 passed.

**First readings (242 scored hours, 0–24 h, 17–18 Dec, provisional):**
- BMKG MAE 0.77 °C vs persistence 0.49 °C → **skill −56%**: on day one, "same as yesterday" beats BMKG. Known handicaps: BMKG publishes **whole degrees only** (0 of 3,879 values has a decimal; rounding alone costs ≈ 0.24 °C MAE), and persistence comes from the same reanalysis used as truth. Removing BMKG's mean bias (−0.46 °C) would still leave ≈ 0.68 °C. Re-read after 2–4 weeks of changing weather before drawing any conclusion.
- **Elevation:** Open-Meteo already downscales reanalysis to each village's 90 m-DEM height (Bandung 709 m, Kota Bogor 268 m, Jakarta Utara −3 m). Correlation of per-place bias with elevation: **−0.27** across 20 places; low-lying Semarang (−1.96), Kab. Bekasi (−1.08), Medan (−0.94) and Denpasar (−0.93) run as cool as Bandung (−0.96). Elevation is not the main explanation on current data.
- **Other variables (0–24 h):** humidity MAE 3.0 %-pts, bias +1.5 (BMKG more humid); wind speed MAE 2.7 km/h, bias −1.6 (BMKG calmer; matched means 3.7 vs 5.3 km/h, same km/h scale); cloud cover MAE 3.2 %-pts, but both sides sit near 97% in the rainy season, so it says little yet.
- **Per place:** 95% intervals ±0.13 to ±0.65 °C; no place has 100 hours yet, so no ranking is shown.

**Not done, by choice:** a climatology baseline needs many years of reanalysis (we hold one year); persistence is the standard naive baseline and is enough until then.

**Deployed to production 2026-12-18 12:24 UTC** (PR #1, squash-merged; CI green): `--full-refresh` of the changed models, then a complete `transform build` (PASS 126, WARN 1, ERROR 0). Lesson: rebuilding the `dim_location` table drops the views that depend on it (Postgres drops them with the table), so a selective `--full-refresh` must be followed by a full build. The daily job always runs one. The `dashboard` workflow on `main` built from production; deploy skipped (publishing off).

**Round 2 (same day): the remaining review points and ideas.**

| Item | What was built | First reading (provisional) |
|---|---|---|
| Problem: earthquakes didn't fit the site's question | Framed as "the other half of BMKG's open data" on Overview; own analysis: publication delay, magnitude bins, depth vs magnitude | 2 quakes seen live, first seen 30 and 55 min after origin (upper bound: hourly polling); 44 events, M2.6–6.8, depth 2–595 km |
| Problem: Data quality spoke to engineers | Renamed **About the data** (same URL `/data-quality`), last in the menu; adds a glossary (reanalysis, lead time, MAE, bias, RMSE, skill, hit rate, false-alarm ratio, not reported) and "How this site is built" | n/a |
| Plain-language summary | "In short" box on Overview, written from the data (MAE, persistence, rain hit rate) | "off by 0.8 °C … worse than assuming yesterday's temperature (0.5 °C) … rain forecast 26% of the time" |
| Error by hour of day | Bar chart (all places) + heatmap place × local hour, diverging scale centred on 0 | Cool bias concentrates 15:00–20:00 local (−0.8 to −2.0 °C, some hours on 1–8 pairs); near 0 at 04:00–07:00 |
| Error on a map | PointMap of places coloured by bias (OpenStreetMap tiles, scale ±2 °C) | n/a |
| Accuracy over time | Daily MAE per lead bucket | 2 days so far |
| What each weather category meant | Table per BMKG category: hours, share that rained, mean / max rain | "Mostly Cloudy" rained 36% of 187 h; "Light Rain" 69% of 29 h; "Mist/Haze" 7 of 7 h (not counted as rain today) |
| Forecast revisions | Hours forecast ≥ 2 times: share changed, oldest vs newest error | 37 hours; BMKG changed 54%; newest error 0.56 °C vs oldest 0.67 °C |
| Collection gaps shown | Hourly timeline on About the data | 13 of 29 hours without a run (the GitHub-scheduler gap, §12e) |

Verified on `dev-dbt`: dbt 127 nodes, PASS 126, WARN 1 (known), ERROR 0: 100 data tests + 4 unit tests; all five pages rendered headless with no console or query errors; ruff clean.

**Fixes before publishing (2026-12-18):** CUAYO logo, favicon and touch icons replace Evidence's; "Built with Evidence" and source-query toggles hidden (`pages/+layout.svelte`); menu ordered Overview → Accuracy → Latest forecast → Earthquakes → About the data; stray spaces before punctuation after values removed; wide tables wrap their headers; forecast-vs-actual chart drops empty series, uses distinct colours and short local-time labels; heatmap rows alphabetical, hours in order, scale centred on 0 °C; map scale centred on 0 °C.

**Web deploy prepared (off until the owner switches it on):** `dashboard.yml` has a `deploy` job gated on the repo variable `PUBLISH_DASHBOARD == 'true'`. It packages the built site as a Vercel Build Output API v3 directory (`scripts/prepare_vercel_output.sh`, `deploy/vercel/config.json`: security headers, clean page routes, immutable asset caching), runs `vercel deploy --prebuilt --prod` (CLI pinned 68.10.0; 39.3.0 was rejected by Vercel's API on 2026-12-21, which now requires ≥ 47.2.2; personal-account token, no build or database access on Vercel), then requests every page on `DASHBOARD_URL` and fails on any non-200. Setup and go-live steps: `docs/operations/deploy.md`. **Set up 2026-12-21:** project `cuayo`; `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, `DASHBOARD_URL` stored in GitHub. A test deploy became production automatically (Vercel promotes a project's first deployment), so https://cuayo.vercel.app is already reachable with the 19 Dec build; `PUBLISH_DASHBOARD` is still unset, so daily runs don't update it.

**Deferred to the redesign build** (need the custom layout): remembered place across pages, Bahasa Indonesia toggle, mobile-first layout, share images per page. **Waiting for data:** rain-category reliability and accuracy-over-time trends need weeks; revisions grow to ~6 issues per hour.

**Dashboard redesign built (2026-12-19).** Built in Evidence: `components/TopBar.svelte` (sticky bar, CUAYO logo top-left, section menu with active underline, sun/moon switch that sets `html[data-theme]`, which Evidence follows and remembers), Evidence's header, sidebar, breadcrumbs and page outline hidden, 1200 px column (`pages/+layout.svelte`); CUAYO light/dark palettes, chart palette and colour scale in `evidence.config.yaml` (`appearance: system`, switcher on); Plus Jakarta Sans + Inter from Google Fonts; Overview rebuilt as cards: hero (MAE, bias, skill), error-by-lead-time bars (`CuayoLeadBars`), six highlight cards with semicircle gauges (`CuayoStat`, `CuayoGauge`), next-hours tiles (`CuayoHours`), place-ranking progress, latest earthquake, read-this-first. Motion: count-up numbers, gauge sweep, bar growth, staggered tiles, card hover lift, theme cross-fade, all off under `prefers-reduced-motion`. Chart colours on Accuracy chosen to read in both modes. Verified: all five pages render in light and dark (1440 px) and the Overview at 390 px with no console or query errors; heading colours checked in both modes. Inner pages keep Evidence's components under the new theme; full card styling there is the next step. README image: Overview, light/dark diagonal split, from the production-data build (site not public yet).

**Motion and scroll fades (2026-12-21).** `components/motion.js`, started once from the layout. Edge fades on everything that scrolls (Evidence tables' `.scrollbox`, Next hours strip, top menu, search results), shown only on the side with more content. Cards and sections rise into view as they scroll in, staggered per row; a head script hides them before first paint and a CSS failsafe shows them after 3 s if the app never starts. Also: page fade-in on navigation (Evidence mounts a new content container per page, so it is pure CSS), a sliding pill under the active menu item, a pointer-following sheen on glass cards, count-up temperature figures, slowly drifting background glows, a pulsing selected place on the map and on the healthy status dot, a glow on the place bar when the focus changes, and animated search results. All motion is off under `prefers-reduced-motion` (content is visible immediately); fades stay, since they are not motion.

**Glassmorphism UI (2026-12-21).** Surfaces are frosted glass over soft colour glows: a fixed `body::before` layer of four radial glows (blue, violet, cyan, warm) behind everything, and cards, strips, tiles, top bar, menus and tooltips using shared tokens (`--glass`, `--glass-strong` for small text in menus and tooltips, `--glass-border`, `--glass-shadow`, `--glass-blur`; light and dark values in `pages/+layout.svelte`). Inner pages put Evidence's tables and charts on one frosted panel (`.cuayo-panel`); data labels are tinted glass. Browsers without `backdrop-filter` get near-opaque surfaces, so text stays readable.

**Overview place focus (2026-12-21).** Choosing a place in the top-bar search (or the focus bar, "Change location", or a map dot) focuses the whole Overview on it: temperature error, error by lead time, highlights, accuracy over time and Next hours follow the place, and the ranking highlights it. The focus lives in the URL (`/?place=<city>`), so reloads and shared links keep it; "Show all places" returns to all 20. The Overview queries now return per-place sums (`city_lead`, `city_daily`, `city_coverage`) that the page adds up in the browser, so switching needs no rebuild. "Rainfall not reported" and "Collection health" stay site-wide (labelled "all places"): pipeline health isn't per place. Fix found on the way: Evidence loads auto-imported components from `dashboard/components` and pages from its template copy, so shared stores (`place-store.js`, `i18n.js`) are kept on `globalThis` to stay one instance.

**Weather-map background (2026-12-27).** Faint contour lines behind every page and a coloured map in the Overview hero, replacing the drawn cloud. The lines are decorative (`scripts/make_contours.py`), not BMKG data; the colours follow BMKG's forecast for the focused place, read from the hours already in the Overview page so they don't wait for the browser database.

**ID / EN language switch (2026-12-21).** Top-bar ID | EN switch on every page (`components/i18n.js`). The choice is stored in the visitor's browser; first visits follow the browser language (Indonesian browsers get ID). A tiny inline script sets `<html lang>` before first paint, and page prose is written twice in `<En>` / `<Id>` blocks that CSS shows by `<html lang>`, so the static pages never flash the wrong language. Short UI strings use `$tr(en, id)`; tables and charts re-render on switch (`{#key $lang}`). Data values are translated for display only: lead buckets, chart series, place sets, yes/no; BMKG weather categories use BMKG's own Indonesian wording (`weather_desc`, new `weather_id` column in `latest_forecast.sql` and `weather_conditions.sql`); dates ("Sen 21 Des"). Numbers keep the decimal point in both languages, so cards, tables and charts read the same. The BMKG credit stays "Sumber: BMKG" with a translated access date; the "BMKG original data" label in ID notes that column labels are translated by CUAYO.

**Overview rebuilt (2026-12-21).** Top bar: pill menu, place search (⌘K / Ctrl K; `components/places.js`, kept in sync with the seed by `tests/test_dashboard_places.py`). Overview: hero with title, actions, drawn SVG cloud and latest-earthquake card (`CuayoHero`); info strip with data period and last update (`CuayoInfoStrip`, new `period_label` / `updated_label` in `data_status.sql`); temperature-error card and error by lead time with overall MAE; six highlight cards with icons (`CuayoIcon`); **Next hours** with a place picker (`CuayoNextHours`) and a **rain map** with hour slider and play (`CuayoRainMap`, Leaflet + OSM tiles, Jabodetabek / Indonesia); **accuracy over time** with Temperature / Rain hit rate / False alarms tabs (`CuayoTrend`); **place ranking** marked provisional until every place has 100 scored hours (`CuayoRank`); four read-this-first cards; two-column attribution footer. The chosen place is remembered in the visitor's browser (`place-store.js`). Three deliberate choices, to stay truthful: the map colours each place by BMKG's forecast weather category (BMKG publishes no radar here); the droplet figure on hour tiles is relative humidity (BMKG gives no rain probability); hours already past in the visitor's clock are dropped, since the site is rebuilt daily. Finding on 21 Dec: MAE is flat across lead times (1.063 / 1.057 / 1.055 °C), so the card says so instead of "error should grow".

## 13. Success criteria

- Every failure scenario in §8 has a passing automated test.
- Scheduled pipeline has run ≥ 4 weeks with freshness passing (gaps explained).
- Running twice adds zero rows; full refresh = incremental.
- The case study states one measured accuracy finding, labelled "vs reanalysis", with its data-point count.
- The dashboard (once the owner decides to publish it) is reachable at a public URL and carries the §3a attribution and original/derived labels on every BMKG page.

## 14. Decisions log

| Date | Decision |
|---|---|
| 2026-12-18 | Publish via GitHub Actions → Vercel (personal Hobby account, token in repo secrets), prebuilt static output, gated by `PUBLISH_DASHBOARD`; smoke-test every page on the production domain (§12f, `docs/operations/deploy.md`) |
| 2026-12-18 | `ingest.yml` GitHub schedule removed; cron-job.org is the only hourly trigger (§12e) |
| 2026-12-18 | Data quality page renamed "About the data" (URL kept) with glossary and build overview; earthquakes kept, framed as BMKG's other open dataset with their own analysis (§12f round 2) |
| 2026-12-18 | Collection gaps shown on an hourly zero-filled timeline bounded by the latest run; quake publication delay measured only for quakes after collection began and labelled an upper bound (§12f round 2) |
| 2026-12-18 | Headline metric = skill vs persistence, not raw MAE; persistence uses only hours known at issue time; climatology baseline deferred (needs multi-year reanalysis) (§12f) |
| 2026-12-18 | Places ranked only at ≥ 100 scored hours, every MAE shown with a 95% interval; unranked places listed alphabetically (§12f) |
| 2026-12-18 | Humidity, wind speed and cloud cover scored alongside temperature; elevation taken from Open-Meteo's response (90 m DEM), not a separate source (§12f) |
| 2026-12-18 | Dashboard redesign: built in Evidence (not a custom site); top-bar menu, CUAYO logo top-left, Plus Jakarta Sans + Inter, light and dark mode with a switch (§12f) |
| 2026-12-18 | Workflows triggered by cron-job.org (`workflow_dispatch`, fine-grained token, Actions r/w on this repo only); GitHub schedule kept only as a guarded daily backup; dashboard chained to the daily job; daily run fails if collection is > 2 h stale (§12e) |
| 2026-12-17 | 15 locations across WIB/WITA/WIT |
| 2026-12-17 | Dashboard: Evidence.dev, deployed to Vercel (live link) |
| 2026-12-17 | Database: Neon free tier |
| 2026-12-17 | Name: cuayo-weather-data-platform |
| 2026-12-17 | Earthquake flow kept as M9 (in scope) |
| 2026-12-17 | BMKG collected hourly at :17, not every 6 h |
| 2026-12-17 | BMKG facts confirmed from docs: 60 req/min/IP; "Sumber: BMKG" + title, access date, author, direct link; `ws` km/h; visibility = `vs_text` in km; updates 2×/day |
| 2026-12-17 | Location list → 20 active (12 Jabodetabek + 8 cities); 8 retained, 12 added, 19 retired but kept (`is_active`, `monitored_until`); Open-Meteo backfills the new 12 |
| 2026-12-17 | BMKG compliance basis (A reading of Open Data docs + Terms): no written permission within documented scope; §9.1 attribution and §9.4 integrity mandatory; record in docs/compliance/BMKG.md |
| 2026-12-17 | Throttle 45 attempts/min incl. retries (+ ≤ 9 earthquake) < 60/IP; original vs derived labels on every page; measures stored as numeric (migration 005) |
| 2026-12-17 | Hourly collection: 5 parallel workers with own connections, ≤ 50 requests/min; hourly job skips dbt; daily status report with warning annotations |
| 2026-12-17 | Dashboard: classic open-source Evidence 40.1.8 (static, pinned) rather than hosted Evidence Studio; private builds only until BMKG permits |
| 2026-12-17 | Dashboard reads via `cuayo_reader` (marts only); dates/times formatted in Postgres; empty sources return a marked placeholder row |
| 2026-12-17 | R2: keep `local_datetime` as an audit column, tested against UTC + zone on every row |
| 2026-12-17 | Earthquakes keyed by origin time + coordinates; near-duplicates flagged, not merged |
| 2026-12-17 | dbt: `fct_forecast_snapshot` and row-level accuracy are views (storage); incremental models are `fct_weather_actual` and `mart_accuracy_daily`; forecast rain = BMKG category, actual rain = ≥ 0.2 mm / 3 h; no dbt packages |
| 2026-12-17 | Open-Meteo loaded by watermark, not daily partitions; Dagster run history not stored in Neon (`ops.ingestion_run` is the run log); connections autocommit with explicit per-location transactions |
| 2026-12-17 | Added a Jabodetabek set (13 villages, Kemayoran shared) to the 15 national cities → 27 locations; collector uses the direct endpoint `www.bmkg.go.id/publik/cuaca/{adm4}` |
| 2026-12-17 | Measures other than temperature are optional (BMKG omits `tp` at times); hourly slices are all stored; raw JSONB kept 90 days from M2 (§11) |
| 2026-12-17 | ~~BMKG written permission required~~, superseded the same day (below) |
| 2026-12-17 | Neon: `production` branch for data, `test` branch for tests |
| 2026-12-17 | No Docker locally; Docker Compose dropped from v1 |
| 2026-12-17 | 15 locations fixed (§3) |
| 2026-12-17 | Neon: Postgres only, no `neon.ts` (§4a) |
| 2026-12-17 | Per-feature Neon branches (`dev-<feature>`) for schema changes from M2 on |

## 15. Open items

| Item | How to close |
|---|---|
| ~~BMKG rate limit, attribution, units~~ | Closed 2026-12-17 (§3) |
| BMKG rainfall missing rate rising (36% → 50.5% → 61% on day 1; the 12:00 UTC issue has no `tp` at all) | Watch the daily status report; check whether the 00:00 UTC issue keeps carrying rainfall. If BMKG drops it for good, say so on the dashboard and keep rain scoring on the weather category |
| No active WIT location after the 20-location change | Accept (priority list) or add one WIT city later |
| GitHub Actions minutes (private repo, 2,000/month) | Verify the hourly job bills 1 min after the speed-up; revisit if CI usage grows |
| Evidence 40 is unmaintained | Pinned; revisit (Studio, or another static tool) if a security issue or Node incompatibility appears |
| `analysis_date` really UTC | Compare `first_seen_at` of new versions with `analysis_date` after a few days of hourly collection |
| Neon free-tier compute hours vs hourly wake-ups | Check usage in the Neon console after the first week |
| ~~cron-job.org triggers (§12e)~~ | Done 2026-12-18: token + jobs set up, on-time runs confirmed, `ingest.yml` schedule removed |
| Public dashboard | Vercel token + project + GitHub settings (`docs/operations/deploy.md`), then `PUBLISH_DASHBOARD=true` |
| Skill result (−56% on day one) | Re-read after 2–4 weeks; consider a bias-corrected comparison and a climatology baseline once more reanalysis is loaded |
| BMKG rainfall: 100% missing on 18 Dec | First full day with no rainfall values at all; watch whether BMKG has dropped `tp` for good, then say so on the dashboard |
| ~~Migrations on the unpooled URL~~ | Done in M2 |

## 16. Data requirements R1–R4 (2026-12-17): resolved

Measured on a fresh copy of production (Neon `dev-dbt` reset 2026-12-17 09:32 UTC). Accuracy pairs don't exist yet (reanalysis runs through yesterday), so join behaviour is also proven with fixtures in CI and with dbt unit tests.

| # | Requirement | Finding before | Fix / test | Result |
|---|---|---|---|---|
| R1 | Grain and joins | Grain already unique (845/845). No test on the joined output, no exact-hour check, unmatched rows not counted | Uniqueness on `int_forecast_vs_actual` and `fct_forecast_accuracy`; `is_whole_hour` on every join key (BMKG valid/issue, Open-Meteo); singular test: join row count = forecasts with a matching hour (no fan-out, no loss); new `mart_forecast_match_coverage` (matched / awaiting / missing / negative lead) + test that the four add up | 1,054 forecast rows = 1,054 distinct keys; 0 off-hour timestamps; coverage: 0 matched, 1,054 awaiting, **0 missing**, 0 negative lead |
| R2 | Timezones | All stored times UTC (`timestamptz`); BMKG's local clock kept in `raw.bmkg_forecast_step.local_datetime`; no timezone tests | **Decision: keep `local_datetime` as an audit column**; it's what lets every row be checked. Singular test: UTC + location zone = BMKG local clock, every row; `dim_datetime` fixed offsets (+7/+8/+9; Indonesia has no DST); dbt unit test: daily accuracy uses each place's local date (16:00 UTC → 17th WIB, 18th WITA/WIT, 17th Pontianak); pytest: UTC parsing, fixed offsets per zone; CI injects a row one hour off | 0 mismatches: Jakarta 711, Makassar 228, Jayapura 76, Pontianak 39; `dim_datetime` 8,866 hours, 0 offset errors |
| R3 | Rainfall NULLs | **Bug:** the 3-hour actual-rain sum skipped missing hours (under-counted rain). Not yet triggered (no Open-Meteo gaps) | Rain total and `actual_rain` are null unless all 3 hourly rows exist and have values; `mart_accuracy_daily` adds `rain_scored` / `rain_unknown`; dbt unit tests (complete, dry = 0 not null, null hour, absent hour); null-rate tests on BMKG (warn > 60%) and Open-Meteo (warn > 1%); dashboard shows "not reported" vs "0.0 mm" | BMKG rainfall: 532 null, 149 zero, 373 positive, **null rate 50.5%** (up from 36% on day 1; warn at 60%); Open-Meteo 0 nulls in 236,520 rows; dashboard source: every null → "not reported", every 0 → "0.0 mm" |
| R4 | Model validation | No fact→dimension relationship tests; not every fact/mart had a grain test | Relationships from every fact/mart to `dim_location`, `dim_datetime` (hour) and `dim_weather_condition`; grain tests on every fact and mart; incremental = full refresh re-checked | Incremental = full refresh (236,520 rows, content hash match); dbt test inventory: 12 grain (`unique_combination_of_columns`), 3 `unique`, 11 `relationships`, 20 `not_null`, 16 `accepted_range`, 5 `accepted_values`, 3 `is_whole_hour`, 2 `null_rate_below`, 4 singular, 3 unit |

**Bad-data CI step** now injects 7 contract violations (temperature 999, humidity 150, valid time 30 days early, unknown village, negative rainfall, off-hour time, wrong local time); each must fail its own test with status `fail`.
