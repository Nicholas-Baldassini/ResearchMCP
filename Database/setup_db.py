#!/usr/bin/env python3
"""Apply schema.sql to the Supabase Postgres database.

Usage:
    python scripts/setup_db.py

Requires DATABASE_URL in .env (Supabase Dashboard -> Connect -> Session pooler URI).
If you'd rather not add DATABASE_URL, paste schema.sql into the Supabase SQL Editor.
"""

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    load_dotenv(ROOT / ".env")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        sys.exit(
            "DATABASE_URL is not set in .env.\n"
            "Get it from Supabase Dashboard -> Connect -> Session pooler URI,\n"
            "or paste schema.sql into the Supabase SQL Editor manually."
        )

    sql = (ROOT / "schema.sql").read_text()
    print("Connecting to database...")
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
    print("Schema applied: tables, indexes, and search functions are ready.")


if __name__ == "__main__":
    main()
