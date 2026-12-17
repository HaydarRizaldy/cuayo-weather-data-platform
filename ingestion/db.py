"""Database connection and a tiny numbered-SQL migration runner."""

from __future__ import annotations

import sys

import psycopg

from ingestion.config import MIGRATIONS_DIR, database_url


def connect(url: str | None = None) -> psycopg.Connection:
    """Autocommit connection: every write goes through an explicit `conn.transaction()`
    block, which then commits on exit. (Without autocommit, a read outside a block opens
    an implicit transaction and later blocks become savepoints that only commit when the
    connection closes, so a killed run would lose all of its work.)"""
    return psycopg.connect(url or database_url(), autocommit=True)


def migrate(conn: psycopg.Connection) -> list[str]:
    """Apply migrations/NNN_*.sql in order, each once, each in its own transaction."""
    with conn.transaction():
        conn.execute(
            "create table if not exists public.schema_migrations ("
            " name text primary key, applied_at timestamptz not null default now())"
        )
    applied = {r[0] for r in conn.execute("select name from public.schema_migrations")}
    newly = []
    for path in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9]_*.sql")):
        if path.name in applied:
            continue
        with conn.transaction():
            conn.execute(path.read_text(encoding="utf-8"))
            conn.execute("insert into public.schema_migrations (name) values (%s)", (path.name,))
        newly.append(path.name)
    return newly


def migration_url() -> str:
    """DDL goes over Neon's direct (unpooled) endpoint — but only when that endpoint is the
    SAME database as DATABASE_URL. Otherwise (e.g. DATABASE_URL pointed at a dev branch
    while .env.local's unpooled URL is production) use DATABASE_URL itself, so a migration
    can never land on a different database than the one you selected."""
    import os
    from urllib.parse import urlparse

    from ingestion.config import _load_dotenv

    _load_dotenv()
    pooled = database_url()
    direct = os.environ.get("DATABASE_URL_UNPOOLED")
    if not direct:
        return pooled
    p, d = urlparse(pooled), urlparse(direct)
    same = (
        (p.hostname or "").replace("-pooler", "") == (d.hostname or "")
        and p.path == d.path
        and p.username == d.username
    )
    return direct if same else pooled


def main() -> None:
    with connect(migration_url()) as conn:
        done = migrate(conn)
    print("applied: " + (", ".join(done) if done else "nothing (up to date)"))


if __name__ == "__main__":
    sys.exit(main())
