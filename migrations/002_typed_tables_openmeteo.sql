-- 002: typed forecast steps (storage fix, PRD §11) and Open-Meteo reanalysis.

-- One row per location x BMKG issue time x forecast valid time. This is the durable
-- copy of every forecast; raw JSONB payloads are kept only 90 days (ingestion.maintenance).
-- A (location, issue time, valid time) seen again keeps its first values: BMKG serves a
-- different hourly slice each run, so a repeat means the same forecast, not a revision.
create table if not exists raw.bmkg_forecast_step (
    adm4            text        not null,
    analysis_date   timestamptz not null,   -- BMKG issue time (UTC)
    valid_at        timestamptz not null,   -- forecast time (UTC)
    local_datetime  timestamp   not null,   -- as BMKG gives it, in the location's zone
    t               real,                   -- °C
    hu              real,                   -- %
    tcc             real,                   -- %
    tp              real,                   -- mm; null = BMKG omitted it (unknown, not 0)
    weather         smallint,
    weather_desc    text,
    weather_desc_en text,
    ws              real,                   -- km/h
    wd_deg          real,                   -- degrees
    vs_text         text,                   -- visibility, km (as text)
    first_seen_at   timestamptz not null default now(),
    forecast_id     bigint references raw.bmkg_forecast (id) on delete set null,
    primary key (adm4, analysis_date, valid_at)
);

create index if not exists bmkg_forecast_step_valid_idx on raw.bmkg_forecast_step (valid_at);

-- Raw Open-Meteo responses (one per location per request window), kept 90 days.
create table if not exists raw.openmeteo_response (
    id             bigserial primary key,
    adm4           text        not null,
    start_date     date        not null,
    end_date       date        not null,
    payload_sha256 text        not null,
    payload        jsonb       not null,
    http_status    integer     not null,
    fetched_at     timestamptz not null default now(),
    run_id         uuid        not null,
    unique (adm4, start_date, end_date, payload_sha256)
);

-- Hourly reanalysis per location. Upserted: recent days are provisional and get revised,
-- so a re-fetch replaces the values (updated_at shows when).
create table if not exists raw.openmeteo_hourly (
    adm4                 text        not null,
    valid_at             timestamptz not null,
    temperature_2m       real,       -- °C
    relative_humidity_2m real,       -- %
    precipitation        real,       -- mm
    cloud_cover          real,       -- %
    wind_speed_10m       real,       -- km/h
    wind_direction_10m   real,       -- degrees
    weather_code         smallint,   -- WMO code
    first_loaded_at      timestamptz not null default now(),
    updated_at           timestamptz not null default now(),
    primary key (adm4, valid_at)
);

alter table ops.ingestion_run drop constraint if exists ingestion_run_status_check;
alter table ops.ingestion_run add constraint ingestion_run_status_check
    check (status in ('success', 'unchanged', 'quarantined', 'failed', 'skipped'));
