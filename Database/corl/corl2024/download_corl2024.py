#!/usr/bin/env python3
"""Download all CoRL 2024 proceedings PDFs into Database/corl/corl2024/data/.

Scrapes https://proceedings.mlr.press/v270/ for titles and PDF links,
downloads each PDF, and writes a papers.json catalog (title, venue, year,
source_url) consumed by Database/upload.py. Safe to re-run: existing files
are skipped. Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import run_corl_year

if __name__ == "__main__":
    run_corl_year(2024, Path(__file__).resolve().parent)
