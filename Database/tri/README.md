# Toyota Research Institute — robotics publications (collection)

TRI's publication listing spans several divisions; by default only the
**Robotics** division is kept (108 of 299 publications at last count — Energy
& Materials, Automated Driving, Human-Centered AI etc. are skipped; pass
`--all-categories` to take everything). Strong on large behavior models,
diffusion policies, tactile sensing, and manipulation.

**In this corpus:** venue labels `TRI <year>`; PDFs + `papers.json` in
`data/<publication-year>/`. ~59 robotics publications currently resolve to a
PDF (the listing's "Read More" links, which usually point at arXiv).

## Sources

Listing: [tri.global/publications](https://www.tri.global/publications)
(server-rendered Drupal, `?page=N`, ~10 per page)

## Sample papers

- SAFE: Multitask Failure Detection for Vision-Language-Action Models (2025)
- PolyTouch: A Robust Multi-Modal Tactile Sensor for Contact-rich Manipulation (2025)

## Usage

```bash
python Database/tri/download_tri.py              # --limit N / --all-categories
python Database/upload.py tri
```
