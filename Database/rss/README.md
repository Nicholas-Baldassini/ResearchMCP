# RSS — Robotics: Science and Systems (2019–2026)

The premier single-track annual robotics conference: highly selective (~100–200
papers/year), spanning robot learning, manipulation, locomotion, planning,
perception, and HRI. Everything here is core to this corpus's focus.

**In this corpus:** venue labels `RSS 2019` … `RSS 2026`; one subfolder per
year, PDFs + `papers.json` in `rssYYYY/data/`. Proceedings PDFs are fully
open-access — coverage is 100% of each year's program.

## Sources

All years: [roboticsproceedings.org](https://www.roboticsproceedings.org/) ·
[DBLP](https://dblp.org/db/conf/rss/index.html)

| Year | Source scraped | Papers |
|---|---|---|
| 2019 | [rss15 proceedings](https://www.roboticsproceedings.org/rss15/index.html) | 84 |
| 2020 | [rss16 proceedings](https://www.roboticsproceedings.org/rss16/index.html) | 103 |
| 2021 | [rss17 proceedings](https://www.roboticsproceedings.org/rss17/index.html) | 92 |
| 2022 | [rss18 proceedings](https://www.roboticsproceedings.org/rss18/index.html) | 74 |
| 2023 | [rss19 proceedings](https://www.roboticsproceedings.org/rss19/index.html) | 112 |
| 2024 | [rss20 proceedings](https://www.roboticsproceedings.org/rss20/index.html) | 134 |
| 2025 | [rss21 proceedings](https://www.roboticsproceedings.org/rss21/index.html) | 163 |
| 2026 | [rss22 proceedings](https://www.roboticsproceedings.org/rss22/index.html) | 210 |

**RSS 2026 special case:** the rss22 proceedings index page is not published
yet, so titles/sessions come from the
[conference program](https://roboticsconference.org/program/papers/) (which is
also why 2026 is the only year with session/topic categories, e.g.
"Manipulation 1", "World Models & Memory") while PDFs still come from
roboticsproceedings.org.

## Sample papers

- π*₀.₆: a VLA That Learns From Experience (2026)
- LDA-1B: Scaling Latent Dynamics Action Model via Universal Embodied Data Ingestion (2026)
- Learned Perceptive Forward Dynamics Model for Safe and Platform-aware Robotic Navigation (2025)
- Improvisation through Physical Understanding: Using Novel Objects As Tools with Visual Foresight (2019)

## Usage

```bash
python Database/rss/rss2025/download_rss2025.py   # any year; --limit N to smoke test
python Database/upload.py rss2025
```
