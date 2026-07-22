# ICML — International Conference on Machine Learning (robotics/policy subset, 2019–2025)

One of the top machine-learning venues, and a primary home for the
*methods* side of robot learning: latent world models, model-based RL,
representation learning for control, diffusion/flow policies. Ingested here
as a keyword-filtered subset (e.g. 2024: ~121 of 2,696 papers), not the
full conference.

**In this corpus:** venue labels `ICML 2019` … `ICML 2025`; one subfolder
per year, PDFs + `papers.json` in `icmlYYYY/data/`.

## Sources

Official: [https://icml.cc](https://icml.cc) · [DBLP index](https://dblp.org/db/conf/icml/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP listing](https://dblp.org/db/conf/icml/icml2019.html) |
| 2020 | [DBLP listing](https://dblp.org/db/conf/icml/icml2020.html) |
| 2021 | [DBLP listing](https://dblp.org/db/conf/icml/icml2021.html) |
| 2022 | [DBLP listing](https://dblp.org/db/conf/icml/icml2022.html) |
| 2023 | [DBLP listing](https://dblp.org/db/conf/icml/icml2023.html) |
| 2024 | [DBLP listing](https://dblp.org/db/conf/icml/icml2024.html) |
| 2025 | [DBLP listing](https://dblp.org/db/conf/icml/icml2025.html) |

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

- Active Fine-Tuning of Multi-Task Policies (2024)
- MENTOR: Mixture-of-Experts Network with Task-Oriented Perturbation for Visual Reinforcement Learning (2024)
- Visual Representation Learning with Stochastic Frame Prediction (2024)

## Usage

```bash
python Database/icml/icml2024/download_icml2024.py
python Database/upload.py icml2024
```
