#!/usr/bin/env python3
"""Download open-access Science Robotics 2024 papers into Database/scirobotics/scirobotics2024/data/.

Science Robotics is AAAS's high-impact robotics journal. PDFs on the publisher site are subscription-only, so titles come from
Semantic Scholar's index of the venue and each paper's PDF from its arXiv
preprint (preferred) or another open-access copy; paywalled-only papers are
skipped. Writes a papers.json catalog (title, venue "Science Robotics 2024", year,
source_url) consumed by Database/upload.py. Safe to re-run: existing files
are skipped. Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import run_s2_venue_year

if __name__ == "__main__":
    run_s2_venue_year("Science Robotics", 2024, Path(__file__).resolve().parent, label="Science Robotics")
