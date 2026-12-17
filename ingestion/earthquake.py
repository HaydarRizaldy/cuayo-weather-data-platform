"""BMKG earthquake collector (M9). Run hourly: `python -m ingestion.earthquake`.

Three feeds overlap (an event can be the latest, an M5+ and a felt event at once, and
stays in the feeds for many runs). Each event is stored once, keyed by origin time +
coordinates; fields only some feeds carry are merged with coalesce, and `feeds` keeps the
union. Each feed is one transaction; a broken feed is quarantined, the others still load.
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
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from ingestion.db import connect
from ingestion.http import FetchError, fetch, make_client

SOURCE = "bmkg_earthquake"
FEEDS = {
    "latest": "https://www.bmkg.go.id/publik/gempa",
    "m5": "https://www.bmkg.go.id/publik/gempa/m5",
    "felt": "https://www.bmkg.go.id/publik/gempa/dirasakan",
}


class Event(BaseModel):
    model_config = ConfigDict(extra="allow")

    DateTime: str  # "2026-12-12T11:20:37+00:00" (UTC)
    Coordinates: str  # "3.00,126.81"
    Magnitude: str
    Kedalaman: str  # "10 km"
    Wilayah: str
    Potensi: str | None = None
    Dirasakan: str | None = None
    Shakemap: str | None = None

    @field_validator("Coordinates")
    @classmethod
    def two_numbers(cls, v: str) -> str:
        lat, lon = (float(x) for x in v.split(","))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError(f"coordinates out of range: {v}")
        return v

    def row(self, feed: str) -> dict:
        lat, lon = (float(x) for x in self.Coordinates.split(","))
        depth = self.Kedalaman.lower().replace("km", "").strip()
        when = datetime.fromisoformat(self.DateTime)
        if when.utcoffset() is None:
            raise ValueError(f"event time has no offset: {self.DateTime}")
        return {
            "event_time": when.astimezone(UTC),
            "coordinates": self.Coordinates,
            "lat": lat,
            "lon": lon,
            "magnitude": float(self.Magnitude),
            "depth_km": float(depth) if depth else None,
            "region": self.Wilayah,
            "tsunami_potential": self.Potensi,
            "felt_report": self.Dirasakan,
            "shakemap": self.Shakemap,
            "feed": feed,
        }


def parse_feed(body: dict, feed: str) -> list[dict]:
    try:
        gempa = body["Infogempa"]["gempa"]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"missing Infogempa.gempa: {exc}") from exc
    events = gempa if isinstance(gempa, list) else [gempa]  # 'latest' is a single object
    return [Event.model_validate(e).row(feed) for e in events]


UPSERT = """
insert into raw.bmkg_earthquake (event_time, coordinates, lat, lon, magnitude, depth_km,
    region, tsunami_potential, felt_report, shakemap, feeds)
values (%(event_time)s, %(coordinates)s, %(lat)s, %(lon)s, %(magnitude)s, %(depth_km)s,
    %(region)s, %(tsunami_potential)s, %(felt_report)s, %(shakemap)s, array[%(feed)s])
on conflict (event_time, coordinates) do update set
    tsunami_potential = coalesce(raw.bmkg_earthquake.tsunami_potential, excluded.tsunami_potential),
    felt_report       = coalesce(raw.bmkg_earthquake.felt_report, excluded.felt_report),
    shakemap          = coalesce(raw.bmkg_earthquake.shakemap, excluded.shakemap),
    feeds             = (select array_agg(distinct f order by f)
                         from unnest(raw.bmkg_earthquake.feeds || excluded.feeds) f),
    last_seen_at      = now()
returning (xmax = 0) as inserted
"""


@dataclass
class RunSummary:
    run_id: uuid.UUID
    statuses: dict[str, str] = field(default_factory=dict)  # feed -> status
    new_events: int = 0

    @property
    def all_failed(self) -> bool:
        return bool(self.statuses) and all(s == "failed" for s in self.statuses.values())


def _log(conn, run_id, feed, started, status, rows=0, attempts=1, error=None) -> None:
    conn.execute(
        "insert into ops.ingestion_run (run_id, source, source_key, started_at, finished_at,"
        " status, rows_inserted, attempts, error) values (%s,%s,%s,%s,now(),%s,%s,%s,%s)",
        (run_id, SOURCE, feed, started, status, rows, attempts, error),
    )


def collect_feed(conn: psycopg.Connection, client: httpx.Client, feed: str, run_id, **fetch_kw):
    started = datetime.now(UTC)
    try:
        res = fetch(client, FEEDS[feed], **fetch_kw)
    except FetchError as exc:
        with conn.transaction():
            _log(conn, run_id, feed, started, "failed", attempts=exc.attempts, error=str(exc))
        return "failed", 0
    body = None
    try:
        body = json.loads(res.text)
        rows = parse_feed(body, feed)
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        with conn.transaction():
            conn.execute(
                "insert into raw.quarantine (source, source_key, error, payload, raw_text, run_id)"
                " values (%s,%s,%s,%s,%s,%s)",
                (
                    SOURCE,
                    feed,
                    str(exc)[:2000],
                    Jsonb(body) if isinstance(body, dict) else None,
                    None if isinstance(body, dict) else res.text[:20000],
                    run_id,
                ),
            )
            _log(
                conn,
                run_id,
                feed,
                started,
                "quarantined",
                attempts=res.attempts,
                error=str(exc)[:2000],
            )
        return "quarantined", 0
    sha = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    with conn.transaction():
        conn.execute(
            "insert into raw.bmkg_earthquake_response (feed, payload_sha256, payload,"
            " http_status, run_id) values (%s,%s,%s,%s,%s)"
            " on conflict (feed, payload_sha256) do nothing",
            (feed, sha, Jsonb(body), res.status, run_id),
        )
        new = sum(1 for r in rows if conn.execute(UPSERT, r).fetchone()[0])
        status = "success" if new else "unchanged"
        _log(conn, run_id, feed, started, status, rows=new, attempts=res.attempts)
    return status, new


def run(conn, client, *, interval_s: float = 1.1, sleep=time.sleep, **fetch_kw) -> RunSummary:
    """3 feeds, 1.1 s apart, <= 3 attempts each: at most 9 BMKG requests per run — counted
    in the per-IP budget alongside the forecast collector (docs/compliance/BMKG.md)."""
    summary = RunSummary(run_id=uuid.uuid4())
    for i, feed in enumerate(FEEDS):
        if i:
            sleep(interval_s)
        status, new = collect_feed(conn, client, feed, summary.run_id, **fetch_kw)
        summary.statuses[feed] = status
        summary.new_events += new
    return summary


def main() -> int:
    with connect() as conn, make_client() as client:
        s = run(conn, client)
    print(f"run {s.run_id}: {s.statuses}, new events: {s.new_events}")
    return 1 if s.all_failed else 0


if __name__ == "__main__":
    sys.exit(main())
