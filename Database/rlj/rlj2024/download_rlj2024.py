#!/usr/bin/env python3
"""Download RLJ (Reinforcement Learning Journal) 2024 papers into
Database/rlj/rlj2024/data/.

RLJ publishes the proceedings of RLC (the Reinforcement Learning Conference,
first held 2024) - pure policy-learning content, fully open access. Titles
come from Semantic Scholar's index; PDFs from arXiv preprints or the
journal's open-access copies. Writes a papers.json catalog consumed by
Database/upload.py. Safe to re-run: existing files are skipped.
Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import run_s2_venue_year

if __name__ == "__main__":
    run_s2_venue_year("RLJ", 2024, Path(__file__).resolve().parent)
