# Google Research publications (collection)

The full Google Research publication index (~12,000 papers across ~758 listing
pages) — this is the one deliberately **broad** source in the corpus: it
includes Google's robotics team output alongside ML, systems, and other areas.
Papers carry the venue string shown on the listing (e.g. `ICML 2019`,
`arXiv 2026`, or the full conference name) plus the year.

Note: this covers **research.google only** — Google DeepMind publishes
separately (deepmind.google) and is not included; its publications page is
fully client-side rendered and would need a headless-browser scraper.

**In this corpus:** PDFs + `papers.json` in `data/<publication-year>/`.

## Sources

Listing: [research.google/pubs](https://research.google/pubs/) (server-rendered,
`?page=N`, page count read from the site's `data-max-pages`)

## How papers are fetched

Each listing card gives title + venue + year; the paper's detail page is then
fetched to find an arXiv link (preferred) or a direct PDF link. A full run
takes hours, so scope it with `--pages N`; resolution progress is checkpointed
after **every page** into `data/resolved.json` / `data/unresolved.json`, so
interrupted runs resume where they left off. `--retry-unresolved` retries
known misses; `--arxiv-fallback` additionally title-searches arXiv for papers
whose detail page has no link (~3s per miss).

## Sample papers

- Gaze Target Estimation Anywhere with Concepts (2026)
- Amplification by Shuffling: From Local to Central Differential Privacy (SODA 2019)

## Usage

```bash
python Database/google/download_google.py --pages 5   # first 5 listing pages
python Database/upload.py google
```
