#!/usr/bin/env python3
"""Download open-access IROS 2025 papers into Database/iros/iros2025/data/.

IROS proceedings on IEEE Xplore are subscription-only, so titles come from
Semantic Scholar's index of the proceedings and each paper's PDF from its
arXiv preprint (preferred) or another open-access copy; IEEE-only papers are
skipped. Writes a papers.json catalog (title, venue, year, source_url)
consumed by Database/upload.py. Safe to re-run: existing files are skipped.
Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import run_s2_venue_year

if __name__ == "__main__":
    run_s2_venue_year("IROS", 2025, Path(__file__).resolve().parent)
