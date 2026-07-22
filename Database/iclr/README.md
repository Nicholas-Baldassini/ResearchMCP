# ICLR — International Conference on Learning Representations (robotics/policy subset, 2019–2025)

One of the top machine-learning venues, and a primary home for the
*methods* side of robot learning: latent world models, model-based RL,
representation learning for control, diffusion/flow policies. Ingested here
as a keyword-filtered subset (e.g. 2024: ~164 of 2,845 papers), not the
full conference.

**In this corpus:** venue labels `ICLR 2019` … `ICLR 2025`; one subfolder
per year, PDFs + `papers.json` in `iclrYYYY/data/`.

## Sources

Official: [https://iclr.cc](https://iclr.cc) · [DBLP index](https://dblp.org/db/conf/iclr/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2019.html) |
| 2020 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2020.html) |
| 2021 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2021.html) |
| 2022 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2022.html) |
| 2023 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2023.html) |
| 2024 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2024.html) |
| 2025 | [DBLP listing](https://dblp.org/db/conf/iclr/iclr2025.html) |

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

- Open-World Reinforcement Learning over Long Short-Term Imagination (2024)
- Contractive Dynamical Imitation Policies for Efficient Out-of-Sample Recovery (2024)
- AHA: A Vision-Language-Model for Detecting and Reasoning Over Failures in Robotic Manipulation (2024)

## Usage

```bash
python Database/iclr/iclr2024/download_iclr2024.py
python Database/upload.py iclr2024
```
