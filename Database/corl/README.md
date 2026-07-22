# CoRL — Conference on Robot Learning (2019–2025)

The leading venue at the intersection of machine learning and robotics:
imitation & reinforcement learning, VLAs, sim-to-real, dexterous manipulation.
Proceedings are published open-access on PMLR (Proceedings of Machine Learning
Research), so coverage is 100% with official PDFs.

**In this corpus:** venue labels `CoRL 2019` … `CoRL 2025`; one subfolder per
year, PDFs + `papers.json` in `corlYYYY/data/`. `source_url` points at each
paper's PMLR abstract page.

## Sources

All volumes: [proceedings.mlr.press](https://proceedings.mlr.press/) ·
[DBLP](https://dblp.org/db/conf/corl/index.html)

| Year | Source scraped | Papers |
|---|---|---|
| 2019 | [PMLR v100](https://proceedings.mlr.press/v100/) | 110 |
| 2020 | [PMLR v155](https://proceedings.mlr.press/v155/) | 165 |
| 2021 | [PMLR v164](https://proceedings.mlr.press/v164/) | 166 |
| 2022 | [PMLR v205](https://proceedings.mlr.press/v205/) | 197 |
| 2023 | [PMLR v229](https://proceedings.mlr.press/v229/) | 201 |
| 2024 | [PMLR v270](https://proceedings.mlr.press/v270/) | 264 |
| 2025 | [PMLR v305](https://proceedings.mlr.press/v305/) | 263 |

Note: PMLR hosts older volumes' PDFs itself; v305 (2025) serves PDFs from
`raw.githubusercontent.com/mlresearch` — the scraper handles both.

## Sample papers

- π0.5: a Vision-Language-Action Model with Open-World Generalization (2025)
- Data Retrieval with Importance Weights for Few-Shot Imitation Learning (2025)
- Data Efficient Reinforcement Learning for Legged Robots (2019)

## Usage

```bash
python Database/corl/corl2024/download_corl2024.py
python Database/upload.py corl2024
```
