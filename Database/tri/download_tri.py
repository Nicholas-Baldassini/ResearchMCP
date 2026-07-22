#!/usr/bin/env python3
"""Download Toyota Research Institute robotics publications into Database/tri/data/.

Paginates https://www.tri.global/publications (server-rendered Drupal listing,
~10 per page). Each entry carries a title, a division + date line, and a
"Read More" link that usually points at arXiv — that link supplies the PDF.
TRI publishes beyond robotics (Energy & Materials, Human-Centered AI, ...);
by default only divisions matching "robot" are kept — pass --all-categories
to take everything. Writes a papers.json catalog (title, venue "TRI <year>",
year, source_url) consumed by Database/upload.py. Safe to re-run: existing
files are skipped. Use --limit N for a smoke test.
"""

import argparse
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (
    ARXIV_ABS_RE,
    clean_title,
    download_pdfs,
    fetch,
    safe_filename,
    unique_filename,
    write_metadata,
)

LIST_URL = "https://www.tri.global/publications?page={}"
PAGE_DELAY_S = 0.3

ITEM_SPLIT = 'class="publication-item'
TITLE_RE = re.compile(r'<a href="/research/[^"]*"[^>]*>(.*?)</a>', re.S)
META_RE = re.compile(r'publication-meta">\s*(.*?)\s*</div>', re.S)
READMORE_RE = re.compile(r'<a href="(https?://[^"]+)"[^>]*>\s*Read More', re.I)
ARXIV_ID_RE = re.compile(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})")


def parse_page(page: str) -> list[dict]:
    pubs = []
    for chunk in page.split(ITEM_SPLIT)[1:]:
        tm = TITLE_RE.search(chunk)
        if not tm:
            continue
        meta_m = META_RE.search(chunk)
        meta = clean_title(meta_m.group(1)) if meta_m else ""
        ym = re.search(r"(\d{4})\s*$", meta)
        rm = READMORE_RE.search(chunk)
        pubs.append(
            {
                "title": clean_title(tm.group(1)),
                "category": meta.split("|")[0].strip(),
                "year": int(ym.group(1)) if ym else None,
                "link": rm.group(1) if rm else None,
            }
        )
    return pubs


def resolve_pdf(link: str | None) -> tuple[str | None, str | None]:
    """(source_url, pdf_url) from a Read More link; arXiv preferred."""
    if not link:
        return None, None
    m = ARXIV_ID_RE.search(link)
    if m:
        return f"https://arxiv.org/abs/{m.group(1)}", f"https://arxiv.org/pdf/{m.group(1)}"
    if link.lower().endswith(".pdf") or "openreview.net/pdf" in link:
        return link, link
    return None, None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs (smoke test)")
    parser.add_argument(
        "--all-categories",
        action="store_true",
        help="Keep every TRI division, not just those matching 'robot'",
    )
    args = parser.parse_args()

    pubs, n = [], 0
    while True:
        page_pubs = parse_page(fetch(LIST_URL.format(n)))
        if not page_pubs:
            break
        pubs.extend(page_pubs)
        n += 1
        time.sleep(PAGE_DELAY_S)
    if not pubs:
        sys.exit("No publications parsed from tri.global - has the page changed?")
    print(f"Found {len(pubs)} publications across {n} listing pages")

    by_category = Counter(p["category"] for p in pubs)
    if not args.all_categories:
        pubs = [p for p in pubs if "robot" in p["category"].lower()]
        skipped_cats = {c: k for c, k in by_category.items() if "robot" not in c.lower()}
        print(f"Keeping {len(pubs)} robotics publications; skipping by division: {skipped_cats}")

    used_names: set[str] = set()
    seen_titles: set[str] = set()
    records, no_pdf = [], 0
    for p in pubs:
        if not p["title"] or p["title"].lower() in seen_titles:
            continue
        seen_titles.add(p["title"].lower())
        source_url, pdf_url = resolve_pdf(p["link"])
        if not pdf_url:
            no_pdf += 1
            continue
        name = unique_filename(safe_filename(p["title"]), used_names)
        records.append(
            {
                "file": f"{p['year'] or 'unknown'}/{name}.pdf",
                "title": p["title"],
                "session": None,
                "venue": f"TRI {p['year']}" if p["year"] else "TRI",
                "year": p["year"],
                "source_url": source_url,
                "_pdf_url": pdf_url,
            }
        )
    if no_pdf:
        print(f"{no_pdf} publications have no arXiv/PDF link and are skipped")

    data_dir = Path(__file__).resolve().parent / "data"
    write_metadata(data_dir, records)
    download_pdfs(records, data_dir, args.limit)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted.")
