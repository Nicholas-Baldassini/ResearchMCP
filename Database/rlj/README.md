# RLJ — Reinforcement Learning Journal / RLC (2024–2025)

The Reinforcement Learning Journal publishes the proceedings of RLC (the
Reinforcement Learning Conference, first held 2024): pure policy-learning
content — value learning, exploration, offline RL, model-based RL — fully
open access. Small (~90 papers/year) and exactly on-theme for robot policy
learning; ingested in full (no keyword filter).

**In this corpus:** venue labels `RLJ 2024`, `RLJ 2025`; one subfolder per
year, PDFs + `papers.json` in `rljYYYY/data/`.

## Sources

Official: [rlj.cs.umass.edu](https://rlj.cs.umass.edu/) ·
[RLC](https://rl-conference.cc/) ·
[DBLP index](https://dblp.org/db/journals/rlj/index.html)
([vol. 1 = 2024](https://dblp.org/db/journals/rlj/rlj1.html))

Titles come from Semantic Scholar (venue string `RLJ`); PDFs from arXiv
preprints or the journal's open-access copies.

## Sample papers

- Demystifying the Recency Heuristic in Temporal-Difference Learning (2024)

## Usage

```bash
python Database/rlj/rlj2024/download_rlj2024.py
python Database/upload.py rlj2024
```
