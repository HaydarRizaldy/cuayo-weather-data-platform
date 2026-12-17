"""Turn a connection URL into Evidence's source variable (EVIDENCE_SOURCE__cuayo__connectionString).

    uv run python scripts/dashboard_env.py READER_DATABASE_URL >> "$GITHUB_ENV"   # CI
    eval "$(uv run python scripts/dashboard_env.py READER_DATABASE_URL --export)" # local

Writes KEY=VALUE lines to stdout (redirect them; don't print them to a log)."""

from __future__ import annotations

import os
import shlex
import sys

from ingestion.config import _load_dotenv


def main(argv: list[str]) -> int:
    var = argv[0] if argv else "READER_DATABASE_URL"
    _load_dotenv()
    url = os.environ[var]
    prefix = "export " if "--export" in argv else ""
    value = shlex.quote(url) if prefix else url
    # One URL carries host, credentials, database and sslmode.
    print(f"{prefix}EVIDENCE_SOURCE__cuayo__connectionString={value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
