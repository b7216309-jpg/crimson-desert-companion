#!/usr/bin/env python3
"""Initialize the Crimson Desert SQLite database from schema.sql."""

import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent / "crimson_desert.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def init_db(db_path: Path = DB_PATH, schema_path: Path = SCHEMA_PATH) -> None:
    """Create the database and apply the schema."""
    if db_path.exists():
        print(f"Database already exists at {db_path}")
        resp = input("Drop and recreate? [y/N] ").strip().lower()
        if resp != "y":
            print("Aborted.")
            return
        db_path.unlink()

    schema_sql = schema_path.read_text(encoding="utf-8")
    conn = sqlite3.connect(str(db_path))
    conn.executescript(schema_sql)
    conn.close()
    print(f"Database created at {db_path}")
    print(f"Tables: {count_tables(db_path)}")


def count_tables(db_path: Path = DB_PATH) -> int:
    """Count tables in the database."""
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'fts%' AND name NOT LIKE 'sqlite%'"
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


if __name__ == "__main__":
    if "--path" in sys.argv:
        idx = sys.argv.index("--path")
        DB_PATH = Path(sys.argv[idx + 1])
    init_db()
