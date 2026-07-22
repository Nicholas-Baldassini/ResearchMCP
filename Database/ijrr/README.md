# IJRR — The International Journal of Robotics Research (2019–2025)

One of the oldest and most prestigious robotics journals (~90 papers/year):
long-form, high-impact work — locomotion, manipulation, benchmarks, datasets.

**In this corpus:** venue labels `IJRR 2019` … `IJRR 2025`; one subfolder per
year, PDFs + `papers.json` in `ijrrYYYY/data/`. Open-access coverage is high.
The Semantic Scholar venue query string is `Int. J. Robotics Res.` (the full
journal name returns almost nothing — do not "fix" it).

## Sources

Journal: [SAGE](https://journals.sagepub.com/home/ijr) ·
[DBLP index](https://dblp.org/db/journals/ijrr/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP vol. 38](https://dblp.org/db/journals/ijrr/ijrr38.html) |
| 2020 | [DBLP vol. 39](https://dblp.org/db/journals/ijrr/ijrr39.html) |
| 2021 | [DBLP vol. 40](https://dblp.org/db/journals/ijrr/ijrr40.html) |
| 2022 | [DBLP vol. 41](https://dblp.org/db/journals/ijrr/ijrr41.html) |
| 2023 | [DBLP vol. 42](https://dblp.org/db/journals/ijrr/ijrr42.html) |
| 2024 | [DBLP vol. 43](https://dblp.org/db/journals/ijrr/ijrr43.html) |
| 2025 | [DBLP vol. 44](https://dblp.org/db/journals/ijrr/ijrr44.html) |

## How papers are fetched (open-access subset)

IJRR PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- Reinforcement learning for versatile, dynamic, and robust bipedal locomotion control (2024)
- FMB: A functional manipulation benchmark for generalizable robotic learning (2024)
- MARS-LVIG dataset: A multi-sensor aerial robots SLAM dataset (2024)

## Usage

```bash
python Database/ijrr/ijrr2024/download_ijrr2024.py
python Database/upload.py ijrr2024
```
