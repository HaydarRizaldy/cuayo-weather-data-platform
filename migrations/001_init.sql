-- 001: raw + ops schemas for M1 (BMKG forecast collector).
-- raw is append-only and written only by ingestion; dbt never writes here.

create schema if not exists raw;
create schema if not exists ops;

-- One row per distinct forecast payload BMKG served for a location.
-- Idempotency: the same (location, issue time, content) is stored once,
-- no matter how often the hourly job runs. A changed payload for the same
-- issue time (a re-publish) is kept as its own row.
create table if not exists raw.bmkg_forecast (
    id              bigserial primary key,
    adm4            text        not null,
    analysis_date   timestamptz not null,           -- BMKG issue time (model run), UTC
    payload_sha256  text        not null,
    payload         jsonb       not null,
    http_status     integer     not null,
    first_seen_at   timestamptz not null default now(),  -- first fetch that returned this payload
    run_id          uuid        not null,
    unique (adm4, analysis_date, payload_sha256)
);

create index if not exists bmkg_forecast_seen_idx on raw.bmkg_forecast (first_seen_at);

-- Payloads that failed validation. Never loaded further; kept for diagnosis.
create table if not exists raw.quarantine (
    id          bigserial primary key,
    source      text        not null,
    source_key  text,                     -- e.g. adm4
    error       text        not null,
    payload     jsonb,
    raw_text    text,                     -- when the body wasn't valid JSON
    received_at timestamptz not null default now(),
    run_id      uuid        not null
);

-- One row per source x location per run: the operational log.
create table if not exists ops.ingestion_run (
    id            bigserial primary key,
    run_id        uuid        not null,
    source        text        not null,
    source_key    text,
    started_at    timestamptz not null,
    finished_at   timestamptz not null,
    status        text        not null check (status in ('success', 'unchanged', 'quarantined', 'failed')),
    rows_inserted integer     not null default 0,
    attempts      integer     not null default 1,
    error         text
);

create index if not exists ingestion_run_started_idx on ops.ingestion_run (started_at);
