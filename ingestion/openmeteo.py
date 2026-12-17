"""Open-Meteo historical (reanalysis) collector (M2). Run daily:
`python -m ingestion.openmeteo` (add `--days 365` for a first backfill).

Per location, a watermark (latest hour loaded) decides the window: from
watermark - 7 days (to pick up revised provisional values) to yesterday (UTC).
A location with no data starts `--days` back. Each location is one transaction, and
values are upserted, so a killed run can simply be re-run (F6): finished locations
re-fetch a small window and change nothing; unfinished ones load normally.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

import httpx
import psycopg
from psycopg.types.json import Jsonb

from ingestion.config import Location, load_locations
from ingestion.db import connect
from ingestion.http import FetchError, fetch, make_client

SOURCE = "openmeteo_archive"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
VARIABLES = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "weather_code",
)
REVISION_WINDOW_DAYS = 7
# A 1-year request costs ~18 of Open-Meteo's 600 per minute; 2 s apart keeps a
# full backfill of every active location (20 x ~18 = ~360) inside one minute's budget.
REQUEST_INTERVAL_S = 2.0


class OpenMeteoError(ValueError):
    pass


@dataclass
class RunSummary:
    run_id: uuid.UUID
    statuses: dict[str, str] = field(default_factory=dict)

    @property
    def all_failed(self) -> bool:
        return bool(self.statuses) and all(s == "failed" for s in self.statuses.values())


def window(watermark: datetime | None, today: date, backfill_days: int) -> tuple[date, date] | None:
    """The date range to fetch, or None if there's nothing new to ask for."""
    end = today - timedelta(days=1)
    if watermark is None:
        start = today - timedelta(days=backfill_days)
    else:
        start = watermark.date() - timedelta(days=REVISION_WINDOW_DAYS)
    return (start, end) if start <= end else None


def parse_hourly(body: dict) -> list[tuple]:
    """(valid_at, *VARIABLES) rows; hours where every variable is null are dropped
    (Open-Meteo pads days it doesn't have yet with nulls)."""
    try:
        hourly = body["hourly"]
        times = hourly["time"]
        columns = [hourly[v] for v in VARIABLES]
    except (KeyError, TypeError) as exc:
        raise OpenMeteoError(f"missing field: {exc}") from exc
    if any(len(c) != len(times) for c in columns):
        raise OpenMeteoError("hourly arrays have different lengths")
    if body.get("utc_offset_seconds", 0) != 0:
        raise OpenMeteoError("expected UTC times")
    rows = []
    for i, t in enumerate(times):
        values = [c[i] for c in columns]
        if all(v is None for v in values):
            continue
        rows.append((datetime.fromisoformat(t).replace(tzinfo=UTC), *values))
    return rows


def _log(conn, run_id, adm4, started, status, rows=0, attempts=1, error=None) -> None:
    conn.execute(
        "insert into ops.ingestion_run (run_id, source, source_key, started_at, finished_at,"
        " status, rows_inserted, attempts, error) values (%s,%s,%s,%s,now(),%s,%s,%s,%s)",
        (run_id, SOURCE, adm4, started, status, rows, attempts, error),
    )


def watermark(conn: psycopg.Connection, adm4: str) -> datetime | None:
    return conn.execute(
        "select max(valid_at) from raw.openmeteo_hourly where adm4 = %s", (adm4,)
    ).fetchone()[0]


UPSERT = (
    "insert into raw.openmeteo_hourly (adm4, valid_at, " + ", ".join(VARIABLES) + ")"
    " values (%s, %s, " + ", ".join(["%s"] * len(VARIABLES)) + ")"
    " on conflict (adm4, valid_at) do update set "
    + ", ".join(f"{v} = excluded.{v}" for v in VARIABLES)
    + ", updated_at = now()"
    " where (" + ", ".join(f"raw.openmeteo_hourly.{v}" for v in VARIABLES) + ")"
    " is distinct from (" + ", ".join(f"excluded.{v}" for v in VARIABLES) + ")"
)


def collect_location(
    conn: psycopg.Connection,
    client: httpx.Client,
    loc: Location,
    run_id: uuid.UUID,
    *,
    today: date,
    backfill_days: int,
    **fetch_kw,
) -> str:
    started = datetime.now(UTC)
    span = window(watermark(conn, loc.adm4), today, backfill_days)
    if span is None:
        with conn.transaction():
            _log(conn, run_id, loc.adm4, started, "skipped")
        return "skipped"
    start, end = span
    params = {
        "latitude": loc.lat,
        "longitude": loc.lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(VARIABLES),
        "timezone": "UTC",
    }
    try:
        res = fetch(client, ARCHIVE_URL, params, **fetch_kw)
    except FetchError as exc:
        with conn.transaction():
            _log(conn, run_id, loc.adm4, started, "failed", attempts=exc.attempts, error=str(exc))
        return "failed"

    body = None
    try:
        body = json.loads(res.text)
        rows = parse_hourly(body)
    except (json.JSONDecodeError, OpenMeteoError) as exc:
        with conn.transaction():
            conn.execute(
                "insert into raw.quarantine (source, source_key, error, payload, raw_text, run_id)"
                " values (%s,%s,%s,%s,%s,%s)",
                (
                    SOURCE,
                    loc.adm4,
                    str(exc)[:2000],
                    Jsonb(body) if isinstance(body, dict) else None,
                    None if isinstance(body, dict) else res.text[:20000],
                    run_id,
                ),
            )
            _log(
                conn,
                run_id,
                loc.adm4,
                started,
                "quarantined",
                attempts=res.attempts,
                error=str(exc)[:2000],
            )
        return "quarantined"

    sha = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    with conn.transaction():
        conn.execute(
            "insert into raw.openmeteo_response (adm4, start_date, end_date, payload_sha256,"
            " payload, http_status, run_id) values (%s,%s,%s,%s,%s,%s,%s)"
            " on conflict (adm4, start_date, end_date, payload_sha256) do nothing",
            (loc.adm4, start, end, sha, Jsonb(body), res.status, run_id),
        )
        with conn.cursor() as cur:
            cur.executemany(UPSERT, [(loc.adm4, *r) for r in rows])
            changed = max(cur.rowcount, 0)
        status = "success" if changed else "unchanged"
        _log(conn, run_id, loc.adm4, started, status, rows=changed, attempts=res.attempts)
    return status


def run(
    conn: psycopg.Connection,
    client: httpx.Client,
    locations: list[Location],
    *,
    today: date | None = None,
    backfill_days: int = 365,
    interval_s: float = REQUEST_INTERVAL_S,
    sleep=time.sleep,
    **fetch_kw,
) -> RunSummary:
    today = today or datetime.now(UTC).date()
    summary = RunSummary(run_id=uuid.uuid4())
    for i, loc in enumerate(locations):
        if i:
            sleep(interval_s)
        summary.statuses[loc.adm4] = collect_location(
            conn,
            client,
            loc,
            summary.run_id,
            today=today,
            backfill_days=backfill_days,
            sleep=sleep,
            **fetch_kw,
        )
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=365, help="history for locations with no data")
    args = ap.parse_args(argv)
    with connect() as conn, make_client(timeout=60) as client:
        summary = run(conn, client, load_locations(), backfill_days=args.days)
    counts: dict[str, int] = {}
    for s in summary.statuses.values():
        counts[s] = counts.get(s, 0) + 1
    print(f"run {summary.run_id}: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 1 if summary.all_failed else 0


if __name__ == "__main__":
    sys.exit(main())
