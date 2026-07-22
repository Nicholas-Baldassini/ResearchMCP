# Science Robotics (2019–2025)

AAAS's high-impact robotics journal (~80 papers/year): landmark systems and
learning results, but also a significant share of medical/micro/soft robotics.
Low open-access rate (~20–25%), so the per-year yield here is small — the
papers that do land tend to be the high-profile learning/locomotion ones.

**In this corpus:** venue labels `Science Robotics 2019` … `Science Robotics
2025`; one subfolder per year, PDFs + `papers.json` in `sciroboticsYYYY/data/`.

## Sources

Journal: [science.org/journal/scirobotics](https://www.science.org/journal/scirobotics)
(volume 4 = 2019 … volume 10 = 2025)

## How papers are fetched (open-access subset)

Science Robotics PDFs are subscription-only at the publisher, and bulk scraping the
publisher site is not permitted. Titles therefore come from the
[Semantic Scholar](https://www.semanticscholar.org/) bulk API's index of the
venue, and a paper is included only when an open copy exists — its arXiv
preprint (preferred; `source_url` is the arXiv abs page) or another
open-access PDF known to Semantic Scholar. Paywalled-only papers are skipped
with a printed count.

## Sample papers

- Learning robust autonomous navigation and locomotion for wheeled-legged robots (2024)
- Magnetic soft microfiberbots for robotic embolization (2024)

## Usage

```bash
python Database/scirobotics/scirobotics2024/download_scirobotics2024.py
python Database/upload.py scirobotics2024
```
