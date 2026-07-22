# T-RO — IEEE Transactions on Robotics (2019–2025)

The field's flagship journal (~250–300 papers/year): mature, in-depth work on
SLAM, control, manipulation, motion planning, and system design.

**In this corpus:** venue labels `T-RO 2019` … `T-RO 2025`; one subfolder per
year, PDFs + `papers.json` in `troYYYY/data/`. About two-thirds of each year
resolves to an open copy (2024: ~66% of 290 indexed papers).

## Sources

Journal: [IEEE Xplore](https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=8860) ·
[DBLP index](https://dblp.org/db/journals/trob/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP vol. 35](https://dblp.org/db/journals/trob/trob35.html) |
| 2020 | [DBLP vol. 36](https://dblp.org/db/journals/trob/trob36.html) |
| 2021 | [DBLP vol. 37](https://dblp.org/db/journals/trob/trob37.html) |
| 2022 | [DBLP vol. 38](https://dblp.org/db/journals/trob/trob38.html) |
| 2023 | [DBLP vol. 39](https://dblp.org/db/journals/trob/trob39.html) |
| 2024 | [DBLP vol. 40](https://dblp.org/db/journals/trob/trob40.html) |
| 2025 | [DBLP vol. 41](https://dblp.org/db/journals/trob/trob41.html) |

## How papers are fetched (open-access subset)

T-RO PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- FAST-LIVO2: Fast, Direct LiDAR–Inertial–Visual Odometry (2024)
- Present and Future of SLAM in Extreme Environments: The DARPA SubT Challenge (2024)
- How NeRFs and 3-D Gaussian Splatting Are Reshaping SLAM: A Survey (2024)

## Usage

```bash
python Database/tro/tro2024/download_tro2024.py
python Database/upload.py tro2024
```
