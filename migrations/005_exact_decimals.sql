-- 005: store measured values as exact decimals (numeric), not 4-byte floats (real).
-- BMKG publishes e.g. tp = 0.1 mm; as real it came back as 0.100000001490116 (189 of 315
-- rainfall values on 2026-12-17). BMKG Terms of Use §9.4 (data integrity): values must
-- stay as published. real -> numeric conversion recovers the published decimal (PostgreSQL
-- uses the shortest exact representation), so existing rows are corrected in place.
--
-- dbt views read these columns, and PostgreSQL won't change a column type under a view:
-- drop the dbt view layer here; the next `dbt build` recreates it (incremental tables need
-- one full refresh because their column types change).
drop schema if exists staging cascade;
drop schema if exists intermediate cascade;
drop view if exists marts.fct_forecast_snapshot, marts.fct_forecast_accuracy,
    marts.mart_latest_forecast, marts.mart_pipeline_health, marts.mart_forecast_match_coverage
    cascade;

alter table raw.bmkg_forecast_step
    alter column t      type numeric using t::numeric,
    alter column hu     type numeric using hu::numeric,
    alter column tcc    type numeric using tcc::numeric,
    alter column tp     type numeric using tp::numeric,
    alter column ws     type numeric using ws::numeric,
    alter column wd_deg type numeric using wd_deg::numeric;

alter table raw.openmeteo_hourly
    alter column temperature_2m       type numeric using temperature_2m::numeric,
    alter column relative_humidity_2m type numeric using relative_humidity_2m::numeric,
    alter column precipitation        type numeric using precipitation::numeric,
    alter column cloud_cover          type numeric using cloud_cover::numeric,
    alter column wind_speed_10m       type numeric using wind_speed_10m::numeric,
    alter column wind_direction_10m   type numeric using wind_direction_10m::numeric;

alter table raw.bmkg_earthquake
    alter column magnitude type numeric using magnitude::numeric,
    alter column depth_km  type numeric using depth_km::numeric;
