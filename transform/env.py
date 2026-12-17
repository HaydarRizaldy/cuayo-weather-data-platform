"""dbt-postgres needs host/user/password/dbname separately; the platform keeps one URL.
`dbt_env()` splits a connection URL into the DBT_* variables dbt/profiles.yml reads."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

DBT_DIR = Path(__file__).resolve().parent.parent / "dbt"


def dbt_env(url: str) -> dict[str, str]:
    u = urlparse(url)
    q = parse_qs(u.query)
    return {
        "DBT_HOST": u.hostname or "localhost",
        "DBT_PORT": str(u.port or 5432),
        "DBT_USER": unquote(u.username or ""),
        "DBT_PASSWORD": unquote(u.password or ""),
        "DBT_DBNAME": u.path.lstrip("/") or "postgres",
        "DBT_SSLMODE": q.get("sslmode", ["prefer"])[0],
    }


def apply_dbt_env(var: str = "DATABASE_URL") -> None:
    """Set DBT_* from the given URL variable (default DATABASE_URL), unless already set."""
    from ingestion.config import _load_dotenv

    _load_dotenv()
    url = os.environ.get(var)
    if not url:
        raise SystemExit(f"{var} is not set")
    for k, v in dbt_env(url).items():
        os.environ.setdefault(k, v)
