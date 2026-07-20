#!/usr/bin/env python3
"""Show usage statistics from the usage_log table.

Usage:
    python Database/stats.py            # last 30 days
    python Database/stats.py --days 7
"""

import argparse
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        sys.exit("DATABASE_URL is not set in .env")

    with psycopg.connect(database_url) as conn:
        q = conn.execute

        section(f"Totals (last {args.days} days)")
        total, ips = q(
            """select count(*) filter (where method = 'tools/call'),
                      count(distinct client_ip)
               from usage_log
               where created_at > now() - make_interval(days => %s)""",
            (args.days,),
        ).fetchone()
        print(f"tool calls: {total}   distinct IPs (~users): {ips}")

        section("By client app (connections)")
        for client, n in q(
            """select coalesce(arguments->>'client', 'unknown'), count(*)
               from usage_log
               where method = 'initialize'
                 and created_at > now() - make_interval(days => %s)
               group by 1 order by 2 desc""",
            (args.days,),
        ).fetchall():
            print(f"  {client}: {n}")

        section("By tool")
        for tool, n in q(
            """select tool_name, count(*)
               from usage_log
               where method = 'tools/call'
                 and created_at > now() - make_interval(days => %s)
               group by 1 order by 2 desc""",
            (args.days,),
        ).fetchall():
            print(f"  {tool}: {n}")

        section("By IP (~per person)")
        for ip, n, last in q(
            """select client_ip, count(*) filter (where method = 'tools/call'),
                      max(created_at)
               from usage_log
               where created_at > now() - make_interval(days => %s)
               group by 1 order by 2 desc limit 20""",
            (args.days,),
        ).fetchall():
            print(f"  {ip}: {n} calls (last seen {last:%Y-%m-%d %H:%M})")

        section("Recent searches")
        for created, tool, query in q(
            """select created_at, tool_name, arguments->>'query'
               from usage_log
               where method = 'tools/call' and arguments ? 'query'
               order by created_at desc limit 15"""
        ).fetchall():
            print(f"  {created:%m-%d %H:%M}  [{tool}] {query}")

    print()


if __name__ == "__main__":
    main()
