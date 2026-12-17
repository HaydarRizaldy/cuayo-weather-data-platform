"""CI only: fill an empty database with deterministic data from the recorded fixtures,
shifted so forecasts and reanalysis overlap (needed for the accuracy models)."""

from __future__ import annotations

import copy
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from psycopg.types.json import Jsonb

from ingestion.bmkg_forecast import insert_steps, payload_hash
from ingestion.db import connect, migrate
from ingestion.models import ForecastPayload
from ingestion.openmeteo import UPSERT, parse_hourly

FIX = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "recorded"
ADM4 = "31.71.03.1001"


def _shift(ts: str, delta: timedelta, fmt: str) -> str:
    raw = ts.replace("Z", "")
    for f in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return (datetime.strptime(raw, f) + delta).strftime(fmt)
        except ValueError:
            continue
    raise ValueError(ts)


def main() -> int:
    url = os.environ["DATABASE_URL"]
    bmkg = json.loads((FIX / f"bmkg_forecast_{ADM4}.json").read_text())
    om = json.loads((FIX / "openmeteo_archive_jakarta.json").read_text())
    # Move the forecast back so its valid times fall inside the reanalysis fixture.
    first = datetime.fromisoformat(bmkg["data"][0]["cuaca"][0][0]["analysis_date"])
    delta = datetime(2026, 12, 5) - first
    shifted = copy.deepcopy(bmkg)
    for day in shifted["data"][0]["cuaca"]:
        for st in day:
            st["analysis_date"] = _shift(st["analysis_date"], delta, "%Y-%m-%dT%H:%M:%S")
            st["datetime"] = _shift(st["datetime"], delta, "%Y-%m-%dT%H:%M:%SZ")
            st["local_datetime"] = _shift(st["local_datetime"], delta, "%Y-%m-%d %H:%M:%S")
    with connect(url) as conn:
        migrate(conn)
        parsed = ForecastPayload.model_validate(shifted)
        with conn.transaction():
            fid = conn.execute(
                "insert into raw.bmkg_forecast (adm4, analysis_date, payload_sha256, payload,"
                " http_status, run_id) values (%s,%s,%s,%s,200,gen_random_uuid()) returning id",
                (ADM4, parsed.analysis_date, payload_hash(shifted), Jsonb(shifted)),
            ).fetchone()[0]
            n_steps = insert_steps(conn, ADM4, parsed, fid)
            with conn.cursor() as cur:
                cur.executemany(UPSERT, [(ADM4, *r) for r in parse_hourly(om)])
            conn.execute(
                "insert into ops.ingestion_run (run_id, source, source_key, started_at,"
                " finished_at, status) values (gen_random_uuid(), 'bmkg_forecast', %s, %s, %s,"
                " 'success')",
                (ADM4, datetime.now(UTC), datetime.now(UTC)),
            )
    print(f"loaded {n_steps} forecast steps and reanalysis for {ADM4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
