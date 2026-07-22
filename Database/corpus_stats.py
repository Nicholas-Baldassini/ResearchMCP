#!/usr/bin/env python3
"""Corpus pipeline status per venue: cataloged -> downloaded -> uploaded.

For every venue folder (Database/<venue>/ or Database/<family>/<venue>/):
  catalog     papers listed in data/papers.json (the venue's known papers)
  dl / to-dl  PDFs on disk vs. still to download
  up / to-up  rows in Supabase (matched by source_path, like upload.py) vs.
              local PDFs not yet uploaded
  no-pdf      papers with no findable open-access PDF (unresolved.json)

Venues whose download script has never been run show as "not downloaded".
Cloud counts need SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY in .env; pass
--no-cloud to skip them (faster, offline).

Usage:
    python Database/corpus_stats.py
    python Database/corpus_stats.py --no-cloud
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

DB_DIR = Path(__file__).resolve().parent
ROOT = DB_DIR.parent
METADATA_FILENAME = "papers.json"


def tint(code: str, text: str) -> str:
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


GREEN, YELLOW, RED, DIM, BOLD = "32", "33", "31", "2", "1"


def discover_venues() -> list[Path]:
    """Every folder holding a download script, whether or not data/ exists yet."""
    scripts = list(DB_DIR.glob("*/download_*.py")) + list(DB_DIR.glob("*/*/download_*.py"))
    return sorted({s.parent for s in scripts}, key=lambda p: p.name)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def count_uploaded(sb, source_paths: list[str]) -> int:
    """How many of these papers are in the papers table (chunked source_path IN)."""
    total = 0
    for i in range(0, len(source_paths), 200):
        res = (
            sb.table("papers")
            .select("id", count="exact")
            .in_("source_path", source_paths[i : i + 200])
            .limit(1)
            .execute()
        )
        total += res.count or 0
    return total


def get_supabase():
    load_dotenv(ROOT / ".env")
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and key):
        return None
    try:
        from supabase import create_client

        return create_client(url, key)
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-cloud", action="store_true", help="Skip Supabase queries")
    args = parser.parse_args()

    sb = None if args.no_cloud else get_supabase()
    if not args.no_cloud and sb is None:
        print(tint(DIM, "(no Supabase credentials in .env - uploaded columns unavailable)\n"))

    header = f"{'venue':<13} {'catalog':>7} {'dl':>6} {'to-dl':>6} {'up':>6} {'to-up':>6} {'no-pdf':>6}"
    print(tint(BOLD, header))
    print("-" * len(header))

    totals = {"catalog": 0, "dl": 0, "todl": 0, "up": 0, "toup": 0, "nopdf": 0}
    cloud_ok = sb is not None
    for venue_dir in discover_venues():
        name = venue_dir.name
        data_dir = venue_dir / "data"
        if not data_dir.is_dir():
            print(f"{name:<13} " + tint(DIM, "not downloaded"))
            continue

        catalog = load_json(data_dir / METADATA_FILENAME, [])
        catalog_paths = [r["file"] for r in catalog]
        disk_paths = [str(p.relative_to(data_dir)) for p in data_dir.rglob("*.pdf")]
        unresolved = load_json(data_dir / "unresolved.json", [])
        n_cat, n_dl = len(catalog_paths), len(disk_paths)
        to_dl = max(0, len(set(catalog_paths) - set(disk_paths)))

        up_s, toup_s = tint(DIM, f"{'?':>6}"), tint(DIM, f"{'?':>6}")
        if sb is not None:
            try:
                uploaded = count_uploaded(sb, sorted(set(catalog_paths) | set(disk_paths)))
            except Exception:
                cloud_ok = False
            else:
                to_up = max(0, len(set(disk_paths)) - uploaded)
                color = GREEN if to_up == 0 and to_dl == 0 else (RED if uploaded == 0 else YELLOW)
                up_s = tint(color, f"{uploaded:>6}")
                toup_s = tint(color, f"{to_up:>6}")
                totals["up"] += uploaded
                totals["toup"] += to_up

        totals["catalog"] += n_cat
        totals["dl"] += n_dl
        totals["todl"] += to_dl
        totals["nopdf"] += len(unresolved)
        nopdf_s = f"{len(unresolved):>6}" if unresolved else f"{'':>6}"
        print(
            f"{name:<13} {n_cat:>7} {n_dl:>6} "
            + tint(RED if to_dl else GREEN, f"{to_dl:>6}")
            + f" {up_s} {toup_s} {nopdf_s}"
        )

    print("-" * len(header))
    up_tot = f"{totals['up']:>6} {totals['toup']:>6}" if cloud_ok else f"{'?':>6} {'?':>6}"
    print(tint(BOLD, f"{'TOTAL':<13} {totals['catalog']:>7} {totals['dl']:>6} {totals['todl']:>6} {up_tot} {totals['nopdf']:>6}"))

    if sb is not None and cloud_ok:
        try:
            papers = sb.table("papers").select("id", count="exact").limit(1).execute().count or 0
            chunks = sb.table("chunks").select("id", count="exact").limit(1).execute().count or 0
            print(f"\nSupabase: {papers} papers, {chunks} chunks total")
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted.")
