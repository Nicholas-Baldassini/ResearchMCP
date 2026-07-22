# Humanoids — IEEE-RAS International Conference on Humanoid Robots (2019–2025)

The dedicated venue for humanoid robotics (~125 papers/year): whole-body
control, bipedal locomotion, teleoperation, humanoid learning. Small but
dead-center for this corpus.

**In this corpus:** venue labels `Humanoids 2019` … `Humanoids 2025`; one
subfolder per year, PDFs + `papers.json` in `humanoidsYYYY/data/`. Roughly
60% of each year resolves to an open copy. Note the conference skipped/merged
some pandemic-era editions (the 2020 edition ran in July 2021), so some years
are thin — the year filter follows the publication year.

## Sources

All years: [DBLP index](https://dblp.org/db/conf/humanoids/index.html)

| Year | Per-year listing |
|---|---|
| 2019 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2019.html) |
| 2020 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2020.html) |
| 2021 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2021.html) |
| 2022 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2022.html) |
| 2023 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2023.html) |
| 2024 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2024.html) |
| 2025 | [DBLP listing](https://dblp.org/db/conf/humanoids/humanoids2025.html) |

## How papers are fetched (open-access subset)

Humanoids PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- Flow Matching Imitation Learning for Multi-Support Manipulation (2024)
- Large Language Models for Orchestrating Bimanual Robots (2024)

## Usage

```bash
python Database/humanoids/humanoids2024/download_humanoids2024.py
python Database/upload.py humanoids2024
```
