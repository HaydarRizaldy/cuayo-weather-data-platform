"""Run every dashboard source query directly against Postgres (READER_DATABASE_URL) and
fail with the SQL error. Classic Evidence hangs instead of failing on a broken source
query, so CI runs this before `npm run sources`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg

from ingestion.config import _load_dotenv

SOURCES = Path(__file__).resolve().parent.parent / "dashboard" / "sources" / "cuayo"


def main() -> int:
    _load_dotenv()
    failed = 0
    with psycopg.connect(os.environ["READER_DATABASE_URL"], autocommit=True) as conn:
        for f in sorted(SOURCES.glob("*.sql")):
            try:
                n = conn.execute(f"select count(*) from ({f.read_text()}) q").fetchone()[0]
                print(f"ok    {f.name}: {n} rows")
            except psycopg.Error as exc:
                failed += 1
                print(f"ERROR {f.name}: {str(exc).strip().splitlines()[0]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
