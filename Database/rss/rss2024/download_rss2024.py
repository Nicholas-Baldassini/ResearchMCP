#!/usr/bin/env python3
"""Download all RSS 2024 proceedings PDFs into Database/rss/rss2024/data/.

Scrapes https://www.roboticsproceedings.org/rss20/ for titles and PDF links,
downloads each PDF, and writes a papers.json catalog (title, venue, year,
source_url) consumed by Database/upload.py. Safe to re-run: existing files
are skipped. Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import run_rss_year

if __name__ == "__main__":
    run_rss_year(2024, Path(__file__).resolve().parent)
