"""CI only (F4): after inject_bad_rows.py, `dbt test` must have failed — and on the
expected tests, not on something else. Reads dbt's run_results.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inject_bad_rows import EXPECTED_FAILURES  # noqa: E402

RESULTS = Path(__file__).resolve().parent.parent / "dbt" / "target" / "run_results.json"


def main() -> int:
    results = json.loads(RESULTS.read_text())["results"]
    # Only a real "fail" counts as catching bad data; an "error" means the test's SQL
    # broke, so it checked nothing.
    failed = {r["unique_id"].split(".")[2] for r in results if r["status"] == "fail"}
    errored = sorted(r["unique_id"].split(".")[2] for r in results if r["status"] == "error")

    def caught(expected: str) -> bool:
        return any(f.startswith(expected) for f in failed)

    missing = sorted(e for e in EXPECTED_FAILURES if not caught(e))
    unexpected = sorted(f for f in failed if not any(f.startswith(e) for e in EXPECTED_FAILURES))
    print("failed tests:", *sorted(failed), sep="\n  ")
    if errored:
        print("tests that errored instead of running:", errored)
        return 1
    if missing:
        print("NOT caught (bad data slipped through):", missing)
    if unexpected:
        print("failed but not expected:", unexpected)
    return 1 if missing or unexpected else 0


if __name__ == "__main__":
    sys.exit(main())
