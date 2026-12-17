#!/usr/bin/env bash
# dbt checks for CI (M5/M6). Needs DATABASE_URL pointing at an EMPTY, disposable database:
# it loads fixtures, builds, checks incremental = full refresh, then injects bad rows and
# requires dbt to catch them (F4).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== load fixtures"
uv run python scripts/load_fixtures.py

echo "== dbt build (must pass)"
uv run python -m transform build

echo "== dbt build again (incremental path) and compare with a full refresh"
uv run python -m transform build
uv run python scripts/check_incremental.py

echo "== inject bad rows; dbt test must fail on exactly the expected tests (F4)"
uv run python scripts/inject_bad_rows.py
if uv run python -m transform test --select staging; then
  echo "ERROR: dbt test passed on bad data"; exit 1
fi
uv run python scripts/check_bad_data.py

echo "== dbt docs"
uv run python -m transform docs generate
echo "ci_dbt: all checks passed"
