"""Give cuayo_reader a fresh random password and print its connection URL to a file
(never to the terminal). Usage:
    uv run python scripts/set_reader_password.py .reader_url   # git-ignored output
"""

from __future__ import annotations

import os
import secrets
import sys
from urllib.parse import quote, urlparse, urlunparse

from psycopg import sql

from ingestion.config import _load_dotenv
from ingestion.db import connect


def main(out_path: str) -> int:
    _load_dotenv()
    admin = os.environ.get("DATABASE_URL_UNPOOLED") or os.environ["DATABASE_URL"]
    pw = secrets.token_urlsafe(24)
    with connect(admin) as conn:
        conn.execute(sql.SQL("alter role cuayo_reader login password {}").format(sql.Literal(pw)))
    u = urlparse(os.environ["DATABASE_URL"])  # pooled host for app traffic
    netloc = f"cuayo_reader:{quote(pw, safe='')}@{u.hostname}" + (f":{u.port}" if u.port else "")
    with open(out_path, "w") as f:
        f.write(urlunparse(u._replace(netloc=netloc)))
    os.chmod(out_path, 0o600)
    print(f"reader URL written to {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
