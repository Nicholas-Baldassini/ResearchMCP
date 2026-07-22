#!/usr/bin/env python3
"""Download RAI Institute (Boston Dynamics AI Institute) papers into Database/rai/data/.

The papers listing at https://rai-inst.com/resources/papers/ paginates via
JavaScript, so paper detail pages are discovered from the site's Yoast
sitemap instead. Each detail page is fetched to get the title, date, and the
paper's arXiv (preferred) or direct PDF link. Writes a papers.json catalog
(title, venue "RAI Institute <year>", year, source_url) consumed by
Database/upload.py. Safe to re-run: existing files are skipped.
Use --limit N for a smoke test.
"""

import argparse
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (
    clean_title,
    download_pdfs,
    fetch,
    find_arxiv_link,
    arxiv_pdf_for,
    safe_filename,
    unique_filename,
    write_metadata,
)

SITEMAP_URL = "https://rai-inst.com/resources-sitemap.xml"
PAPER_URL_RE = re.compile(r"<loc>(https://rai-inst\.com/resources/papers/[^<]+)</loc>")
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
OG_TITLE_RE = re.compile(r'property="og:title"\s+content="([^"]+)"')
DATE_RE = re.compile(r'property="article:published_time"\s+content="(\d{4})-')
PDF_HREF_RE = re.compile(r'href="(https?://[^"]+\.pdf(?:[?#][^"]*)?)"')
DETAIL_DELAY_S = 0.3


def parse_detail(url: str) -> dict | None:
    try:
        page = fetch(url, timeout=30)
    except Exception as e:
        print(f"  FAILED to fetch {url} ({e})", file=sys.stderr)
        return None
    tm = H1_RE.search(page) or OG_TITLE_RE.search(page)
    if not tm:
        return None
    title = re.sub(r"\s*[|–-]\s*(The )?(RAI|Robotics and AI) Institute\s*$", "", clean_title(tm.group(1)))
    dm = DATE_RE.search(page)
    year = int(dm.group(1)) if dm else None
    source_url = find_arxiv_link(page)
    if not source_url:
        pm = PDF_HREF_RE.search(page)
        source_url = pm.group(1) if pm else None
    if not source_url:
        return None
    return {"title": title, "year": year, "source_url": source_url}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs (smoke test)")
    args = parser.parse_args()

    urls = sorted(set(PAPER_URL_RE.findall(fetch(SITEMAP_URL))))
    if not urls:
        sys.exit("No paper pages found in the RAI sitemap - has the site changed?")
    print(f"Found {len(urls)} paper pages in the sitemap")

    used_names: set[str] = set()
    seen_titles: set[str] = set()
    records, no_pdf = [], []
    for i, url in enumerate(urls, 1):
        info = parse_detail(url)
        time.sleep(DETAIL_DELAY_S)
        if not info:
            no_pdf.append(url)
            continue
        if info["title"].lower() in seen_titles:
            continue
        seen_titles.add(info["title"].lower())
        name = unique_filename(safe_filename(info["title"]), used_names)
        year = info["year"]
        records.append(
            {
                "file": f"{year or 'unknown'}/{name}.pdf",
                "title": info["title"],
                "session": None,
                "venue": f"RAI Institute {year}" if year else "RAI Institute",
                "year": year,
                "source_url": info["source_url"],
                "_pdf_url": arxiv_pdf_for(info["source_url"]),
            }
        )
        if i % 10 == 0 or i == len(urls):
            print(f"  checked {i}/{len(urls)} pages ({len(records)} with PDFs)")

    if no_pdf:
        print(f"{len(no_pdf)} paper pages had no findable PDF:")
        for u in no_pdf:
            print(f"  - {u}")

    data_dir = Path(__file__).resolve().parent / "data"
    write_metadata(data_dir, records)
    download_pdfs(records, data_dir, args.limit)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted.")
