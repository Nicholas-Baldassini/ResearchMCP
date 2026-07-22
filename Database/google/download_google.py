#!/usr/bin/env python3
"""Download Google Research publications into Database/google/data/.

Paginates through https://research.google/pubs/?page=N (~758 pages, ~12k
publications). Each listing card gives the title, detail-page URL, and a
venue + year string; the detail page is then fetched to find the paper's PDF
(arXiv link preferred, else the first direct .pdf link). PDFs land in
data/<year>/<title>.pdf; a papers.json catalog (title, venue, year,
source_url) is written for Database/upload.py.

A full run makes ~13k HTTP requests and takes hours - scope it with
--pages N (listing pages to walk) and --limit N (PDFs to download).
Resolution progress is cached after every page in data/resolved.json and
data/unresolved.json, so interrupted runs resume where they left off and
re-runs only resolve new publications (--retry-unresolved to retry failures,
--arxiv-fallback to additionally title-search arXiv for papers whose detail
page has no PDF link). Safe to re-run: existing files are skipped.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (
    arxiv_pdf_for,
    arxiv_title_lookup,
    clean_title,
    download_pdfs,
    fetch,
    find_arxiv_link,
    safe_filename,
    unique_filename,
    write_metadata,
)

LIST_URL = "https://research.google/pubs/?page={}"
LIST_DELAY_S = 0.3
DETAIL_DELAY_S = 0.3

CARD_SPLIT = '<div class="row-card">'
HEADING_RE = re.compile(
    r'row-card__heading glue-link" href=("?)([^"\s>]+)\1[^>]*>\s*(.*?)\s*</a>', re.S
)
SUBITEM_RE = re.compile(r'row-card__subheading__item small-text">\s*(.*?)\s*</div>', re.S)
MAX_PAGES_RE = re.compile(r'data-max-pages="(\d+)"')
PDF_HREF_RE = re.compile(r'href="(https?://[^"]+\.pdf(?:[?#][^"]*)?)"')


def parse_listing_page(page: str) -> list[dict]:
    """Cards -> [{title, detail_url, venue, year}] (venue is the last subheading item)."""
    pubs = []
    for card in page.split(CARD_SPLIT)[1:]:
        hm = HEADING_RE.search(card)
        if not hm:
            continue
        title = clean_title(hm.group(3))
        if not title:
            continue
        items = [clean_title(i) for i in SUBITEM_RE.findall(card)]
        venue_text = items[-1] if items else ""
        years = re.findall(r"\((\d{4})\)", venue_text)
        year = int(years[-1]) if years else None
        venue = re.sub(r"\(to appear\)", "", venue_text, flags=re.I)
        if year:
            venue = venue.replace(f"({year})", "")
        venue = re.sub(r"\s+", " ", venue).strip(" ,") or "Google Research"
        if venue.lower().startswith("arxiv"):
            venue = "arXiv"
        if year:
            venue = f"{venue} {year}"
        pubs.append({"title": title, "detail_url": hm.group(2), "venue": venue, "year": year})
    return pubs


def resolve_detail_page(detail_url: str) -> str | None:
    """source_url for a publication: arXiv abs link, else first .pdf link."""
    try:
        page = fetch(detail_url, timeout=30)
    except Exception:
        return None
    finally:
        time.sleep(DETAIL_DELAY_S)
    src = find_arxiv_link(page)
    if src:
        return src
    m = PDF_HREF_RE.search(page)
    return m.group(1) if m else None


def load_json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, help="Only walk the first N listing pages")
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs (smoke test)")
    parser.add_argument(
        "--retry-unresolved",
        action="store_true",
        help="Re-attempt papers that previously had no findable PDF (unresolved.json)",
    )
    parser.add_argument(
        "--arxiv-fallback",
        action="store_true",
        help="When a detail page has no PDF link, try an arXiv title search "
        "(recovers more papers but adds ~3s per miss)",
    )
    args = parser.parse_args()

    data_dir = Path(__file__).resolve().parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    resolved_path = data_dir / "resolved.json"
    unresolved_path = data_dir / "unresolved.json"
    resolved: dict[str, str] = load_json(resolved_path, {})  # title -> source_url
    unresolved: set[str] = set() if args.retry_unresolved else set(load_json(unresolved_path, []))

    first = fetch(LIST_URL.format(1))
    mm = MAX_PAGES_RE.search(first)
    max_pages = int(mm.group(1)) if mm else 1
    n_pages = min(args.pages, max_pages) if args.pages else max_pages
    print(f"Walking {n_pages} of {max_pages} listing pages")

    used_names: set[str] = set()
    seen_titles: set[str] = set()
    records, failed = [], []
    for n in range(1, n_pages + 1):
        page = first if n == 1 else fetch(LIST_URL.format(n))
        pubs = parse_listing_page(page)
        if not pubs:
            print(f"  page {n}: no publications parsed - has the page changed?", file=sys.stderr)
        for pub in pubs:
            key = pub["title"].lower()
            if key in seen_titles:
                continue
            seen_titles.add(key)

            if key in resolved:
                source_url = resolved[key]
            elif key in unresolved:
                failed.append(pub)
                continue
            else:
                source_url = resolve_detail_page(pub["detail_url"])
                if not source_url and args.arxiv_fallback:
                    source_url = arxiv_title_lookup(pub["title"])
                if source_url:
                    resolved[key] = source_url
                else:
                    unresolved.add(key)
                    failed.append(pub)
                    continue

            name = unique_filename(safe_filename(pub["title"]), used_names)
            records.append(
                {
                    "file": f"{pub['year'] or 'unknown'}/{name}.pdf",
                    "title": pub["title"],
                    "session": None,
                    "venue": pub["venue"],
                    "year": pub["year"],
                    "source_url": source_url,
                    "_pdf_url": arxiv_pdf_for(source_url),
                }
            )
        # Persist resolution progress so interrupted runs resume cheaply.
        resolved_path.write_text(json.dumps(resolved, indent=2, ensure_ascii=False) + "\n")
        unresolved_path.write_text(json.dumps(sorted(unresolved), indent=2) + "\n")
        if n % 10 == 0 or n == n_pages:
            print(f"  page {n}/{n_pages}: {len(records)} resolvable, {len(failed)} without a PDF")
        time.sleep(LIST_DELAY_S)

    if not records:
        sys.exit("No downloadable publications found - has the site changed?")
    write_metadata(data_dir, records)
    download_pdfs(records, data_dir, args.limit)
    if failed:
        print(f"\n{len(failed)} publications had no findable PDF (recorded in unresolved.json)")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted - resolution progress is cached per page; re-run to resume.")
