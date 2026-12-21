"""CI only (F4): insert rows that break the data contract. `dbt test` must then fail on
exactly the tests listed in EXPECTED_FAILURES (checked by check_bad_data.py)."""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime, timedelta

from ingestion.db import connect

EXPECTED_FAILURES = {
    # temperature 999 °C
    "accepted_range_stg_bmkg__forecast_step_temperature_c",
    # humidity 150 %
    "accepted_range_stg_bmkg__forecast_step_humidity_pct",
    # valid time 30 days before issue time (bad timestamp)
    "accepted_range_stg_bmkg__forecast_step_lead_hours",
    # unknown village code
    "relationships_stg_bmkg__forecast_step_adm4",
    # negative rainfall in reanalysis
    "accepted_range_stg_openmeteo__hourly_precipitation_mm",
    # R1: forecast time at :30; it would silently miss the hourly join
    "is_whole_hour_stg_bmkg__forecast_step_valid_at",
    # R2: local clock time one hour off from UTC + the location's zone (WIB)
    "assert_bmkg_local_time_matches_timezone",
}


def main() -> int:
    issued = datetime(2026, 12, 6, tzinfo=UTC)
    rows = [
        ("31.71.03.1001", issued, issued + timedelta(hours=101), 999.0, 80.0),
        ("31.71.03.1001", issued, issued + timedelta(hours=102), 30.0, 150.0),
        ("31.71.03.1001", issued, issued - timedelta(days=30), 30.0, 80.0),
        ("99.99.99.9999", issued, issued + timedelta(hours=6), 30.0, 80.0),
    ]
    with connect(os.environ["DATABASE_URL"]) as conn, conn.transaction():
        for adm4, iss, valid, t, hu in rows:
            conn.execute(
                "insert into raw.bmkg_forecast_step (adm4, analysis_date, valid_at,"
                " local_datetime, t, hu) values (%s,%s,%s,%s,%s,%s)",
                (adm4, iss, valid, valid.replace(tzinfo=None) + timedelta(hours=7), t, hu),
            )
        half = issued + timedelta(hours=9, minutes=30)
        wrong_zone = issued + timedelta(hours=12)
        for valid, local in (
            (half, half.replace(tzinfo=None) + timedelta(hours=7)),
            (wrong_zone, wrong_zone.replace(tzinfo=None) + timedelta(hours=8)),  # WITA, not WIB
        ):
            conn.execute(
                "insert into raw.bmkg_forecast_step (adm4, analysis_date, valid_at,"
                " local_datetime, t, hu) values ('31.71.03.1001', %s, %s, %s, 30, 80)",
                (issued, valid, local),
            )
        conn.execute(
            "insert into raw.openmeteo_hourly (adm4, valid_at, temperature_2m, precipitation)"
            " values ('31.71.03.1001', '2026-01-01 00:00+00', 27, -5)"
        )
    print(f"injected {len(rows) + 3} bad rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
