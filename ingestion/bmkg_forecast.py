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
from ingestion.http import FetchError, RateLimiter, fetch, make_client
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
        row = conn.execute(
            "insert into raw.bmkg_forecast (adm4, analysis_date, payload_sha256, payload,"
            " http_status, run_id) values (%s,%s,%s,%s,%s,%s)"
            " on conflict (adm4, analysis_date, payload_sha256) do nothing returning id",
            (loc.adm4, issued, payload_hash(body), Jsonb(body), res.status, run_id),
        ).fetchone()
        steps = insert_steps(conn, loc.adm4, parsed, row[0]) if row else 0
        status = "success" if row else "unchanged"
        _log(conn, run_id, loc.adm4, started, status, rows=steps, attempts=res.attempts)
    return status


STEP_COLUMNS = (
    "adm4, analysis_date, valid_at, local_datetime, t, hu, tcc, tp, weather, weather_desc,"
    " weather_desc_en, ws, wd_deg, vs_text, forecast_id"
)


def insert_steps(conn: psycopg.Connection, adm4: str, parsed: ForecastPayload, forecast_id) -> int:
    """Typed copy of every step (PRD §11). Returns the number of new step rows."""
    issued = parsed.analysis_date
    rows = [
        (
            adm4,
            issued,
            datetime.fromisoformat(st.datetime),
            datetime.fromisoformat(st.local_datetime),
            st.t,
            st.hu,
            st.tcc,
            st.tp,
            st.weather,
            getattr(st, "weather_desc", None),
            getattr(st, "weather_desc_en", None),
            st.ws,
            st.wd_deg,
            st.vs_text,
            forecast_id,
        )
        for st in parsed.steps
    ]
    with conn.cursor() as cur:
        cur.executemany(
            f"insert into raw.bmkg_forecast_step ({STEP_COLUMNS})"
            " values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
            " on conflict (adm4, analysis_date, valid_at) do nothing",
            rows,
        )
        return cur.rowcount if cur.rowcount >= 0 else 0


def reparse(conn: psycopg.Connection) -> int:
    """Build typed steps for stored payloads that don't have them yet (one-off after
    migration 002, or after a parser fix). Safe to re-run."""
    todo = conn.execute(
        "select f.id, f.adm4, f.payload from raw.bmkg_forecast f"
        " where f.payload is not null and not exists"
        " (select 1 from raw.bmkg_forecast_step s where s.forecast_id = f.id) order by f.id"
    ).fetchall()
    total = 0
    for fid, adm4, payload in todo:
        with conn.transaction():
            total += insert_steps(conn, adm4, ForecastPayload.model_validate(payload), fid)
    return total


def run(
    conn: psycopg.Connection | None,
    client: httpx.Client,
    locations: list[Location],
    *,
    interval_s: float = REQUEST_INTERVAL_S,
    sleep=time.sleep,
    workers: int = 1,
    conn_factory=None,
    limiter: RateLimiter | None = None,
    **fetch_kw,
) -> RunSummary:
    """Collect every location.

    workers == 1: one at a time on `conn`, `interval_s` apart (simple; used by tests).
    workers > 1:  that many locations at once, each worker thread with its OWN connection
                  from `conn_factory` (so each location is still its own transaction, F5),
                  every request attempt capped by `limiter` (<= 45/min, BMKG allows 60).
    """
    summary = RunSummary(run_id=uuid.uuid4())
    if workers <= 1 or conn_factory is None:
        for i, loc in enumerate(locations):
            if i:
                sleep(interval_s)
            summary.statuses[loc.adm4] = collect_location(
                conn, client, loc, summary.run_id, **fetch_kw
            )
        return summary

    import threading
    from concurrent.futures import ThreadPoolExecutor

    limiter = limiter or RateLimiter()
    local = threading.local()
    opened: list[psycopg.Connection] = []
    opened_lock = threading.Lock()

    def worker(loc: Location) -> str:
        if not hasattr(local, "conn"):
            local.conn = conn_factory()
            with opened_lock:
                opened.append(local.conn)
        # the limiter is applied inside fetch, to every attempt (retries included)
        return collect_location(
            local.conn, client, loc, summary.run_id, limiter=limiter, **fetch_kw
        )

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(worker, locations))
    finally:
        for c in opened:
            c.close()
    for loc, status in zip(locations, results, strict=True):
        summary.statuses[loc.adm4] = status
    return summary


def main() -> int:
    if "--reparse" in sys.argv:
        with connect() as conn:
            print(f"reparsed: {reparse(conn)} new step rows")
        return 0
    locations = load_locations()
    with make_client() as client:
        summary = run(None, client, locations, workers=5, conn_factory=connect)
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
