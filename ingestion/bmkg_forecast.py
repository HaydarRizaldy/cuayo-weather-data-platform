"""BMKG forecast collector (M1). Run hourly: `python -m ingestion.bmkg_forecast`.

Per location: fetch → validate → insert into raw.bmkg_forecast (idempotent) → log to
ops.ingestion_run. One location failing never stops the others; each location's
writes are one transaction (F5). The process exits non-zero only if every
location failed, so a scheduled run is red when the source is down, not when one
village hiccups.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx
import psycopg
from psycopg.types.json import Jsonb
from pydantic import ValidationError

from ingestion.config import BMKG_FORECAST_URL, REQUEST_INTERVAL_S, Location, load_locations
from ingestion.db import connect
from ingestion.http import FetchError, fetch, make_client
from ingestion.models import ForecastPayload

SOURCE = "bmkg_forecast"


@dataclass
class RunSummary:
    run_id: uuid.UUID
    statuses: dict[str, str] = field(default_factory=dict)  # adm4 -> status

    @property
    def all_failed(self) -> bool:
        return bool(self.statuses) and all(s == "failed" for s in self.statuses.values())


def payload_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _log(conn, run_id, adm4, started, status, rows=0, attempts=1, error=None) -> None:
    conn.execute(
        "insert into ops.ingestion_run (run_id, source, source_key, started_at, finished_at,"
        " status, rows_inserted, attempts, error) values (%s,%s,%s,%s,now(),%s,%s,%s,%s)",
        (run_id, SOURCE, adm4, started, status, rows, attempts, error),
    )


def collect_location(
    conn: psycopg.Connection, client: httpx.Client, loc: Location, run_id: uuid.UUID, **fetch_kw
) -> str:
    started = datetime.now(UTC)
    try:
        res = fetch(client, BMKG_FORECAST_URL.format(adm4=loc.adm4), **fetch_kw)
    except FetchError as exc:
        with conn.transaction():
            _log(conn, run_id, loc.adm4, started, "failed", attempts=exc.attempts, error=str(exc))
        return "failed"

    body: dict | None = None
    try:
        body = json.loads(res.text)
        if not isinstance(body, dict):
            raise ValueError("response is not a JSON object")
        parsed = ForecastPayload.model_validate(body)
        issued = parsed.analysis_date
        if parsed.lokasi.adm4 != loc.adm4:
            raise ValueError(f"asked for {loc.adm4}, got {parsed.lokasi.adm4}")
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        with conn.transaction():
            conn.execute(
                "insert into raw.quarantine (source, source_key, error, payload, raw_text, run_id)"
                " values (%s,%s,%s,%s,%s,%s)",
                (
                    SOURCE,
                    loc.adm4,
                    str(exc)[:2000],
                    Jsonb(body) if body is not None else None,
                    None if body is not None else res.text[:20000],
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

    with conn.transaction():
        cur = conn.execute(
            "insert into raw.bmkg_forecast (adm4, analysis_date, payload_sha256, payload,"
            " http_status, run_id) values (%s,%s,%s,%s,%s,%s)"
            " on conflict (adm4, analysis_date, payload_sha256) do nothing",
            (loc.adm4, issued, payload_hash(body), Jsonb(body), res.status, run_id),
        )
        rows = cur.rowcount
        status = "success" if rows else "unchanged"
        _log(conn, run_id, loc.adm4, started, status, rows=rows, attempts=res.attempts)
    return status


def run(
    conn: psycopg.Connection,
    client: httpx.Client,
    locations: list[Location],
    *,
    interval_s: float = REQUEST_INTERVAL_S,
    sleep=time.sleep,
    **fetch_kw,
) -> RunSummary:
    summary = RunSummary(run_id=uuid.uuid4())
    for i, loc in enumerate(locations):
        if i:
            sleep(interval_s)
        summary.statuses[loc.adm4] = collect_location(conn, client, loc, summary.run_id, **fetch_kw)
    return summary


def main() -> int:
    locations = load_locations()
    with connect() as conn, make_client() as client:
        summary = run(conn, client, locations)
    counts: dict[str, int] = {}
    for s in summary.statuses.values():
        counts[s] = counts.get(s, 0) + 1
    print(f"run {summary.run_id}: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for adm4, s in summary.statuses.items():
        if s in ("failed", "quarantined"):
            print(f"  {adm4}: {s}")
    return 1 if summary.all_failed else 0


if __name__ == "__main__":
    sys.exit(main())
