"""Raw retention (PRD §11): keep JSONB payloads 90 days; typed tables keep everything.

`python -m ingestion.maintenance` — deletes only payloads whose typed rows exist, so
nothing is lost: BMKG payloads must have their steps parsed; Open-Meteo responses are
already reflected in raw.openmeteo_hourly (upserted in the same transaction).
"""

from __future__ import annotations

import sys

import psycopg

from ingestion.db import connect

RAW_RETENTION_DAYS = 90


def prune_raw(conn: psycopg.Connection, days: int = RAW_RETENTION_DAYS) -> dict[str, int]:
    with conn.transaction():
        bmkg = conn.execute(
            "delete from raw.bmkg_forecast f"
            " where f.first_seen_at < now() - make_interval(days => %s)"
            " and exists (select 1 from raw.bmkg_forecast_step s where s.forecast_id = f.id)",
            (days,),
        ).rowcount
        om = conn.execute(
            "delete from raw.openmeteo_response"
            " where fetched_at < now() - make_interval(days => %s)",
            (days,),
        ).rowcount
        quakes = conn.execute(
            "delete from raw.bmkg_earthquake_response"
            " where fetched_at < now() - make_interval(days => %s)",
            (days,),
        ).rowcount
    return {"bmkg_forecast": bmkg, "openmeteo_response": om, "bmkg_earthquake_response": quakes}


def main() -> int:
    with connect() as conn:
        print("pruned:", prune_raw(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
