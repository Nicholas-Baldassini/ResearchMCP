# RA-L — IEEE Robotics and Automation Letters (2019–2025)

The field's highest-volume journal (~1,600 papers/year), with short-format
papers across all of robotics; many are co-presented at ICRA/IROS/CASE.
A core source for current robot learning and control work.

**In this corpus:** venue labels `RA-L 2019` … `RA-L 2025`; one subfolder per
year, PDFs + `papers.json` in `ralYYYY/data/`. Roughly half of each year
resolves to an open copy (2024: ~50% of 1,572 indexed papers). Papers
double-published with ICRA/IROS resolve to the same arXiv PDF and are
deduplicated at upload time by content hash.

## Sources

Journal: [IEEE Xplore](https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=7083369) ·
[RA-L homepage](https://www.ieee-ras.org/publications/ra-l) ·
[DBLP index](https://dblp.org/db/journals/ral/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP vol. 4](https://dblp.org/db/journals/ral/ral4.html) |
| 2020 | [DBLP vol. 5](https://dblp.org/db/journals/ral/ral5.html) |
| 2021 | [DBLP vol. 6](https://dblp.org/db/journals/ral/ral6.html) |
| 2022 | [DBLP vol. 7](https://dblp.org/db/journals/ral/ral7.html) |
| 2023 | [DBLP vol. 8](https://dblp.org/db/journals/ral/ral8.html) |
| 2024 | [DBLP vol. 9](https://dblp.org/db/journals/ral/ral9.html) |
| 2025 | [DBLP vol. 10](https://dblp.org/db/journals/ral/ral10.html) |

## How papers are fetched (open-access subset)

RA-L PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- VLM-Social-Nav: Socially Aware Robot Navigation Through Scoring Using Vision-Language Models (2024)
- DexDiffuser: Generating Dexterous Grasps With Diffusion Models (2024)
- Dynamics and Control of Soft Robots With Implicit Strain Parametrization (2024)

## Usage

```bash
python Database/ral/ral2024/download_ral2024.py
python Database/upload.py ral2024
```
