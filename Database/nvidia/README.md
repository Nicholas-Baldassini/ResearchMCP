# NVIDIA Seattle Robotics Lab (collection)

All publications of NVIDIA's Seattle Robotics Lab (~350 papers, 2018–present):
simulation-driven robot learning, dexterous manipulation, pose estimation,
GPU-accelerated planning. Unlike the yearly venues, papers here carry their
**true publication venue** in the DB (e.g. `CoRL 2024`, `ICRA 2023`,
`RSS 2022`, `arXiv 2025`), so venue filters still work naturally.

**In this corpus:** PDFs + `papers.json` in `data/<publication-year>/`.
~293 of ~347 publications resolve to a PDF.

## Sources

Listing: [research.nvidia.com/labs/srl/publication/](https://research.nvidia.com/labs/srl/publication/)
(single page today; the script follows `/page/N/` pagination if it ever appears)

## How papers are fetched

Three resolution passes: (1) direct arXiv / "Paper" buttons on each
publication card; (2) cards with only a project "Website" link — the page is
fetched and its first arXiv link used; (3) arXiv API title search (exact
normalized-title match). `papers.json` doubles as a resolution cache and
`unresolved.json` records permanent misses, so re-runs are fast;
`--retry-unresolved` retries them.

## Sample papers

- FoundationPose: Unified 6D Pose Estimation and Tracking of Novel Objects (CVPR 2024)
- DexMachina: Functional Retargeting for Bimanual Dexterous Manipulation (ICML 2026)
- Factory: Fast Contact for Robotic Assembly (RSS 2022)

## Usage

```bash
python Database/nvidia/download_nvidia.py        # --limit N / --retry-unresolved
python Database/upload.py nvidia
```
