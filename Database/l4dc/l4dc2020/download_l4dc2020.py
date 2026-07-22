#!/usr/bin/env python3
"""Download all L4DC 2020 proceedings PDFs into Database/l4dc/l4dc2020/data/.

Scrapes the open-access PMLR proceedings of the Learning for Dynamics &
Control conference for titles and PDF links, downloads each PDF, and writes
a papers.json catalog (title, venue, year, source_url) consumed by
Database/upload.py. Safe to re-run: existing files are skipped.
Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import run_l4dc_year

if __name__ == "__main__":
    run_l4dc_year(2020, Path(__file__).resolve().parent)
