"""Acceptance check (PRD §6): incremental models must equal a full refresh.
Run after an incremental `dbt build`; it fingerprints the incremental tables, runs
`dbt run --full-refresh` on them, and compares row counts and content hashes."""

from __future__ import annotations

import os
import subprocess
import sys

from ingestion.db import connect

MODELS = {
    "marts.fct_weather_actual": "adm4, valid_at",
    "marts.mart_accuracy_daily": "adm4, valid_date, lead_bucket",
}
# Bookkeeping columns that legitimately differ between runs.
IGNORE = {"updated_at"}


def fingerprint(conn, table: str, order: str) -> tuple[int, str]:
    schema, name = table.split(".")
    cols = [
        r[0]
        for r in conn.execute(
            "select column_name from information_schema.columns where table_schema=%s"
            " and table_name=%s order by ordinal_position",
            (schema, name),
        )
        if r[0] not in IGNORE
    ]
    row = conn.execute(
        f"select count(*), md5(coalesce(string_agg(t::text, '|' order by {order}), ''))"
        f" from (select {', '.join(cols)} from {table}) t"
    ).fetchone()
    return row[0], row[1]


def main() -> int:
    url = os.environ["DATABASE_URL"]
    with connect(url) as conn:
        before = {t: fingerprint(conn, t, o) for t, o in MODELS.items()}
    select = " ".join(t.split(".")[1] for t in MODELS)
    rc = subprocess.call(
        [sys.executable, "-m", "transform", "run", "--full-refresh", "--select", *select.split()]
    )
    if rc:
        return rc
    with connect(url) as conn:
        after = {t: fingerprint(conn, t, o) for t, o in MODELS.items()}
    ok = True
    for t in MODELS:
        same = before[t] == after[t]
        ok &= same
        print(
            f"{t}: incremental {before[t][0]} rows, full refresh {after[t][0]} rows ->",
            "MATCH" if same else "DIFFERENT",
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
