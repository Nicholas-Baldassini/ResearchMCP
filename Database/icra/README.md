# ICRA — IEEE International Conference on Robotics and Automation (2019–2025)

The largest robotics conference (~1,100–1,800 papers/year), covering the full
breadth of the field: manipulation, locomotion, SLAM, planning, control,
aerial/field robotics, robot learning.

**In this corpus:** venue labels `ICRA 2019` … `ICRA 2025`; one subfolder per
year, PDFs + `papers.json` in `icraYYYY/data/`. Roughly 55–65% of each year
resolves to an open-access PDF (e.g. 2024: 1,072 of 1,792 indexed papers).

## Sources

All years: [IEEE Xplore all proceedings](https://ieeexplore.ieee.org/xpl/conhome/1000639/all-proceedings)

| Year | Per-year listing | Indexed papers |
|---|---|---|
| 2019 | [DBLP listing](https://dblp.org/db/conf/icra/icra2019.html) | ~1124 |
| 2020 | [DBLP listing](https://dblp.org/db/conf/icra/icra2020.html) | ~1218 |
| 2021 | [DBLP listing](https://dblp.org/db/conf/icra/icra2021.html) | ~1390 |
| 2022 | [DBLP listing](https://dblp.org/db/conf/icra/icra2022.html) | ~1112 |
| 2023 | [DBLP listing](https://dblp.org/db/conf/icra/icra2023.html) | ~1470 |
| 2024 | [DBLP listing](https://dblp.org/db/conf/icra/icra2024.html) | ~1792 |
| 2025 | [DBLP listing](https://dblp.org/db/conf/icra/icra2025.html) | ~1013 |

## How papers are fetched (open-access subset)

ICRA PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- Grasp Anything: Combining Teacher-Augmented Policy Gradient Learning with Instance Segmentation to Grasp Arbitrary Objects (2024)
- Sketch-MoMa: Teleoperation for Mobile Manipulator via Interpretation of Hand-Drawn Sketches (2024)

## Usage

```bash
python Database/icra/icra2024/download_icra2024.py
python Database/upload.py icra2024
```
