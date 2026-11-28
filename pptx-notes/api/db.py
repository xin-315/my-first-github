from typing import Any

import psycopg
from psycopg.rows import dict_row

from pipeline.config import ROOT, Settings


def connect(settings: Settings) -> psycopg.Connection[dict[str, Any]]:
    return psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5)


def migrate(settings: Settings) -> None:
    with connect(settings) as db:
        db.execute("SELECT pg_advisory_xact_lock(71061201)")
        db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
        for script in sorted((ROOT / "migrations").glob("*.sql")):
            if db.execute("SELECT 1 FROM schema_migrations WHERE name = %s", (script.name,)).fetchone():
                continue
            db.execute(script.read_text(encoding="utf-8"))
            db.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (script.name,))


if __name__ == "__main__":
    migrate(Settings())
