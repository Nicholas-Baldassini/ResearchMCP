#!/usr/bin/env python3
"""Run venue download scripts from one place instead of cd-ing into each folder.

Usage:
    python download.py                  # list venues with download status
    python download.py all              # run every venue script (google excluded, see below)
    python download.py rss              # run a whole family (all RSS years)
    python download.py rss2026          # run a single venue
    python download.py google --pages 5 # google is opt-in: its full crawl takes hours

Flags forwarded to the venue scripts:
    --limit N     all scripts (smoke test)
    --workers N   yearly venue scripts (rss/corl/icra/... - the flat custom
                  scrapers nvidia/tri/rai/google manage their own concurrency)
    --pages N     google only

Ctrl-C lets the current venue finish its graceful shutdown, then stops (does
not continue to the next venue). Every script skips already-downloaded files,
so re-running resumes where it left off.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from common import BOLD, DIM, METADATA_FILENAME, RED, gradient, tint

DB_DIR = Path(__file__).resolve().parent

# Excluded from 'all': the google crawl walks ~758 listing pages and takes
# hours. Run it deliberately: python download.py google --pages N
ALL_EXCLUDED = {"google"}


def discover_scripts() -> dict[str, Path]:
    """Map venue name -> download script, for flat and nested venue folders."""
    scripts: dict[str, Path] = {}
    for pattern in ("*/download_*.py", "*/*/download_*.py"):
        for script in sorted(DB_DIR.glob(pattern)):
            scripts[script.parent.name] = script
    return scripts


def venue_status(venue_dir: Path) -> tuple[int, int | None]:
    """(local pdf count, catalog total or None if never downloaded)."""
    data_dir = venue_dir / "data"
    local = len(list(data_dir.rglob("*.pdf"))) if data_dir.is_dir() else 0
    total = None
    catalog = data_dir / METADATA_FILENAME
    if catalog.exists():
        try:
            total = len(json.loads(catalog.read_text()))
        except Exception:
            total = None
    return local, total


def print_listing(scripts: dict[str, Path]) -> None:
    script_name = sys.argv[0] or "Database/download.py"
    print("Specify what to download - a venue, a family (e.g. rss), or 'all':")
    sum_local = sum_total = 0
    for venue, script in scripts.items():
        local, total = venue_status(script.parent)
        if total is None:
            status = tint(DIM, f"{'?':>4} total, {local} downloaded (never run)")
            sum_total += local
        else:
            frac = local / total if total else 1.0
            status = tint(gradient(frac), f"{local:>4}/{total:<4} downloaded")
            sum_total += total
        sum_local += local
        note = tint(DIM, "  [excluded from 'all']") if venue in ALL_EXCLUDED else ""
        print(f"  python {script_name} {tint(BOLD, f'{venue:<12}')} ({status}){note}")
    if sum_total:
        frac = sum_local / sum_total
        print(
            f"\nOverall: {tint(gradient(frac), f'{sum_local}/{sum_total} downloaded ({frac:.0%})')}"
            f" - totals grow as never-run venues get their first run"
        )


def run_script(script: Path, args: argparse.Namespace) -> tuple[int, bool]:
    """Run one venue script; returns (exit code, interrupted)."""
    cmd = [sys.executable, str(script)]
    if args.limit:
        cmd += ["--limit", str(args.limit)]
    nested = script.parent.parent != DB_DIR  # yearly venues support --workers
    if args.workers and nested:
        cmd += ["--workers", str(args.workers)]
    if args.pages and script.parent.name == "google":
        cmd += ["--pages", str(args.pages)]

    proc = subprocess.Popen(cmd, cwd=script.parent)
    try:
        return proc.wait(), False
    except KeyboardInterrupt:
        # The child got SIGINT too - let its graceful shutdown finish.
        try:
            rc = proc.wait()
        except KeyboardInterrupt:  # second Ctrl-C: hard stop
            proc.terminate()
            rc = proc.wait()
        return rc, True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target",
        nargs="?",
        help="Venue (rss2026), family (rss), or 'all'. Omit to list venues.",
    )
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs per venue")
    parser.add_argument("--workers", type=int, help="Concurrent downloads (yearly venue scripts)")
    parser.add_argument("--pages", type=int, help="Listing pages to walk (google only)")
    args = parser.parse_args()

    scripts = discover_scripts()
    if not args.target:
        print_listing(scripts)
        return

    if args.target == "all":
        selection = [v for v in scripts if v not in ALL_EXCLUDED]
        for excluded in sorted(ALL_EXCLUDED & set(scripts)):
            print(f"{excluded}: excluded from 'all' (long crawl) - run: "
                  f"python download.py {excluded} --pages N")
    elif args.target in scripts:
        selection = [args.target]
    elif (DB_DIR / args.target).is_dir():  # family folder, e.g. rss / icra
        selection = [v for v, s in scripts.items() if s.parent.parent == DB_DIR / args.target]
    else:
        sys.exit(f"'{args.target}' is not a venue, family, or 'all' "
                 f"(run with no argument to list venues)")

    results: dict[str, int] = {}
    interrupted = False
    for i, venue in enumerate(selection, 1):
        # flush before handing the terminal to the child, or the banner
        # appears after the child's output when stdout is piped
        print(f"\n{tint(BOLD, f'=== {venue} ({i}/{len(selection)}) ===')}", flush=True)
        rc, interrupted = run_script(scripts[venue], args)
        results[venue] = rc
        if interrupted:
            break

    failed = {v: rc for v, rc in results.items() if rc not in (0, 130)}
    not_run = [v for v in selection if v not in results]
    print(f"\n{'Interrupted' if interrupted else 'Done'}. "
          f"venues run={len(results)} ok={len(results) - len(failed)} failed={len(failed)}"
          + (f" not-run={len(not_run)}" if not_run else ""))
    for venue, rc in failed.items():
        print(tint(RED, f"  {venue}: exit code {rc}"), file=sys.stderr)
    if interrupted:
        print("Re-run the same command to resume where it left off.")
    elif results and not failed:
        print("Next: python upload.py all")


if __name__ == "__main__":
    main()
