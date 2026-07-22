#!/usr/bin/env python3
"""Download the robotics/policy-learning slice of NeurIPS 2023 into
Database/neurips/neurips2023/data/.

NeurIPS is a broad ML venue, so only papers matching the robotics/policy
keyword filter (common.ROBOT_POLICY_QUERY: robot*, manipulation, locomotion,
world models, imitation learning, model-based RL, ...) are taken - roughly
100-250 papers per year instead of thousands. Titles come from Semantic
Scholar's index; PDFs from arXiv preprints or other open-access copies
(~85-95% of the slice). Writes a papers.json catalog consumed by
Database/upload.py. Safe to re-run: existing files are skipped.
Use --limit N for a smoke test.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import ROBOT_POLICY_QUERY, run_s2_venue_year

if __name__ == "__main__":
    run_s2_venue_year("NeurIPS", 2023, Path(__file__).resolve().parent, query=ROBOT_POLICY_QUERY)
