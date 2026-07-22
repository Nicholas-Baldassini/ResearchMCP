# NeurIPS — Conference on Neural Information Processing Systems (robotics/policy subset, 2019–2025)

One of the top machine-learning venues, and a primary home for the
*methods* side of robot learning: latent world models, model-based RL,
representation learning for control, diffusion/flow policies. Ingested here
as a keyword-filtered subset (e.g. 2024: ~228 of 4,420 papers), not the
full conference.

**In this corpus:** venue labels `NeurIPS 2019` … `NeurIPS 2025`; one subfolder
per year, PDFs + `papers.json` in `neuripsYYYY/data/`.

## Sources

Official: [https://neurips.cc](https://neurips.cc) · [DBLP index](https://dblp.org/db/conf/nips/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP listing](https://dblp.org/db/conf/nips/nips2019.html) |
| 2020 | [DBLP listing](https://dblp.org/db/conf/nips/neurips2020.html) |
| 2021 | [DBLP listing](https://dblp.org/db/conf/nips/neurips2021.html) |
| 2022 | [DBLP listing](https://dblp.org/db/conf/nips/neurips2022.html) |
| 2023 | [DBLP listing](https://dblp.org/db/conf/nips/neurips2023.html) |
| 2024 | [DBLP listing](https://dblp.org/db/conf/nips/neurips2024.html) |
| 2025 | [DBLP listing](https://dblp.org/db/conf/nips/neurips2025.html) |

## How papers are selected (robotics/policy subset)

This is a broad ML venue, so only the robotics/policy-learning slice is
ingested: the Semantic Scholar bulk API is queried with the venue filter
**plus** the boolean keyword filter `ROBOT_POLICY_QUERY` from
`Database/common.py` (robot*, manipulation, locomotion, teleoperation,
"policy learning", "imitation learning", "world model", "latent dynamics",
"model-based reinforcement learning" — matched against title + abstract).
The filter is deliberately broad: world-model / model-based-RL methods papers
are kept even when they evaluate on games or simulation only, since the
methods transfer to robot policies. Expect ~80% robotics precision.
PDFs come from arXiv preprints or other open-access copies (~85–95% of the
slice resolves).

## Sample papers

- Diffusion for World Modeling: Visual Details Matter in Atari (2024)
- BricksRL: A Platform for Democratizing Robotics and Reinforcement Learning Research (2024)
- OPERA: Automatic Offline Policy Evaluation with Re-weighted Aggregates (2024)

## Usage

```bash
python Database/neurips/neurips2024/download_neurips2024.py
python Database/upload.py neurips2024
```
