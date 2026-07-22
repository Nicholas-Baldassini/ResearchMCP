# IROS — IEEE/RSJ International Conference on Intelligent Robots and Systems (2019–2025)

Alongside ICRA, one of the two flagship general-robotics conferences
(~1,000–1,800 papers/year): perception, navigation, manipulation, legged
robots, aerial robots, robot learning.

**In this corpus:** venue labels `IROS 2019` … `IROS 2025`; one subfolder per
year, PDFs + `papers.json` in `irosYYYY/data/`. Roughly 45–60% of each year
resolves to an open-access PDF (e.g. 2024: 953 of 1,647 indexed papers;
2025: 784 of 1,785).

## Sources

All years: [IEEE Xplore all proceedings](https://ieeexplore.ieee.org/xpl/conhome/1000393/all-proceedings)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP listing](https://dblp.org/db/conf/iros/iros2019.html) |
| 2020 | [DBLP listing](https://dblp.org/db/conf/iros/iros2020.html) |
| 2021 | [DBLP listing](https://dblp.org/db/conf/iros/iros2021.html) |
| 2022 | [DBLP listing](https://dblp.org/db/conf/iros/iros2022.html) |
| 2023 | [DBLP listing](https://dblp.org/db/conf/iros/iros2023.html) |
| 2024 | [DBLP listing](https://dblp.org/db/conf/iros/iros2024.html) |
| 2025 | [DBLP listing](https://dblp.org/db/conf/iros/iros2025.html) |

## How papers are fetched (open-access subset)

IROS PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- Learning Human-to-Humanoid Real-Time Whole-Body Teleoperation (2024)
- Bunny-VisionPro: Real-Time Bimanual Dexterous Teleoperation for Imitation Learning (2024)
- CaT: Constraints as Terminations for Legged Locomotion Reinforcement Learning (2024)

## Usage

```bash
python Database/iros/iros2024/download_iros2024.py
python Database/upload.py iros2024
```
