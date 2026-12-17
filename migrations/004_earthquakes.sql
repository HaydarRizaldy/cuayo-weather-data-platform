-- 004: BMKG earthquakes (M9). Three feeds — latest (autogempa), recent M5+ (m5), recent
-- felt (dirasakan) — overlap, so one event can arrive from several feeds and many runs.

-- Raw feed responses, kept 90 days (ingestion.maintenance).
create table if not exists raw.bmkg_earthquake_response (
    id             bigserial primary key,
    feed           text        not null check (feed in ('latest', 'm5', 'felt')),
    payload_sha256 text        not null,
    payload        jsonb       not null,
    http_status    integer     not null,
    fetched_at     timestamptz not null default now(),
    run_id         uuid        not null,
    unique (feed, payload_sha256)
);

-- One row per event. BMKG gives no event id; the key is origin time (UTC) + coordinates
-- as BMKG writes them. Feed-specific fields (felt report, tsunami potential, shakemap)
-- are merged in from whichever feed has them; `feeds` records every feed it appeared in.
create table if not exists raw.bmkg_earthquake (
    event_time        timestamptz not null,
    coordinates       text        not null,   -- "lat,lon" exactly as BMKG gives it
    lat               double precision not null,
    lon               double precision not null,
    magnitude         real        not null,
    depth_km          real,
    region            text        not null,
    tsunami_potential text,                   -- latest + m5 feeds
    felt_report       text,                   -- latest + felt feeds (MMI scale text)
    shakemap          text,                   -- latest feed (image file name)
    feeds             text[]      not null,
    first_seen_at     timestamptz not null default now(),
    last_seen_at      timestamptz not null default now(),
    primary key (event_time, coordinates)
);

create index if not exists bmkg_earthquake_seen_idx on raw.bmkg_earthquake (first_seen_at);

-- Allow the new source in run-log statuses (unchanged list) — nothing to alter.
