"""Run dbt against a database chosen by URL variable:

uv run python -m transform build                       # DATABASE_URL (production)
uv run python -m transform --db DEV_DATABASE_URL build # Neon dev branch
"""

from __future__ import annotations

import os
import subprocess
import sys

from transform.env import DBT_DIR, apply_dbt_env


def main(argv: list[str]) -> int:
    var = "DATABASE_URL"
    if argv[:1] == ["--db"]:
        var, argv = argv[1], argv[2:]
    apply_dbt_env(var)
    cmd = ["dbt", *argv, "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    return subprocess.call(cmd, env=os.environ)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
