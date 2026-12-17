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


def main() -> None:
    # DDL over a direct connection (Neon's pooled endpoint is for app traffic).
    import os

    from ingestion.config import _load_dotenv

    _load_dotenv()
    with connect(os.environ.get("DATABASE_URL_UNPOOLED") or None) as conn:
        done = migrate(conn)
    print("applied: " + (", ".join(done) if done else "nothing (up to date)"))


if __name__ == "__main__":
    sys.exit(main())
