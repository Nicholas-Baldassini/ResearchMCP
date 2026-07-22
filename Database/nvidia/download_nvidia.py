#!/usr/bin/env python3
"""Download NVIDIA Seattle Robotics Lab publications into Database/nvidia/data/.

Scrapes https://research.nvidia.com/labs/srl/publication/ (~350 publications,
following /page/N/ pagination if the site ever splits the list) and resolves
each entry's PDF in three passes:
  1. Direct arXiv / "Paper" buttons on the publication card.
  2. Entries with only a project "Website" link: fetch the page and use the
     first arXiv link found on it.
  3. Everything else: arXiv API title search (exact normalized-title match,
     3s between queries per arXiv's rate-limit guidance).

PDFs land in data/<year>/<title>.pdf; a papers.json catalog (title, venue like
"CoRL 2024", year, source_url) is written for Database/upload.py. papers.json
also acts as a resolution cache: re-runs only look up papers not already in it.
Entries with no findable PDF are listed at the end and skipped. Safe to re-run:
existing files are skipped. Use --limit N for a smoke test.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (
    METADATA_FILENAME,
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

LIST_URL = "https://research.nvidia.com/labs/srl/publication/"

CARD_SPLIT = 'card-simple view-card'
TITLE_RE = re.compile(r'article-title mb-1 mt-3">\s*(.*?)\s*</div>', re.S)
DATE_RE = re.compile(r'<span class="article-date">\s*(.*?)\s*</span>', re.S)
VENUE_RE = re.compile(r'<span class="pub-publication">\s*(.*?)\s*</span>', re.S)
BTN_RE = re.compile(r'<a class="btn btn-outline-primary[^"]*" href="([^"]*)"[^>]*>\s*([A-Za-z ]+?)\s*</a>')


def fetch_all_list_pages() -> str:
    """The SRL site currently lists everything on one page, but follow
    /publication/page/N/ pagination if it ever appears."""
    pages = [fetch(LIST_URL)]
    n = 2
    while True:
        try:
            page = fetch(f"{LIST_URL}page/{n}/", timeout=30)
        except Exception:
            break
        if CARD_SPLIT not in page:
            break
        pages.append(page)
        n += 1
        time.sleep(0.3)
    if len(pages) > 1:
        print(f"Fetched {len(pages)} listing pages")
    return "".join(pages)


def short_venue(venue_text: str, year: int | None) -> str:
    """'Proceedings of the Conference on Robot Learning (CoRL)' -> 'CoRL 2024'."""
    m = re.search(r"\(([^)]+)\)\s*$", venue_text)
    name = (m.group(1) if m else venue_text).strip()
    if name.lower() in ("arxiv", "arxiv preprint", ""):
        name = "arXiv"
    if year and not name.endswith(str(year)):  # avoid "ICLR 2022 2022"
        name = f"{name} {year}"
    return name


def resolve_pdf(links: dict[str, str]) -> tuple[str | None, str | None]:
    """Return (pdf_url, source_url) from a card's button links, or (None, None)."""
    arxiv = links.get("arXiv")
    if arxiv and "arxiv.org/abs/" in arxiv:
        return arxiv.replace("/abs/", "/pdf/"), arxiv
    paper = links.get("Paper") or links.get("PDF")
    if paper and (paper.lower().endswith(".pdf") or "openreview.net/pdf" in paper):
        return paper, paper
    if arxiv:  # arXiv button pointing straight at a PDF
        return arxiv, arxiv
    return None, None


def parse_cards(page: str) -> list[dict]:
    """One record per publication; _pdf_url/_website are None when absent."""
    used_names: set[str] = set()
    seen_titles: set[str] = set()
    records = []
    for card in page.split(CARD_SPLIT)[1:]:
        tm = TITLE_RE.search(card)
        if not tm:
            continue
        title = clean_title(tm.group(1))
        if not title or title.lower() in seen_titles:
            continue
        seen_titles.add(title.lower())

        dm = DATE_RE.search(card)
        ym = re.search(r"(\d{4})", dm.group(1)) if dm else None
        year = int(ym.group(1)) if ym else None

        vm = VENUE_RE.search(card)
        venue_text = clean_title(vm.group(1)) if vm else ""

        links = dict((label, href) for href, label in BTN_RE.findall(card))
        pdf_url, source_url = resolve_pdf(links)

        name = unique_filename(safe_filename(title), used_names)
        records.append(
            {
                "file": f"{year or 'unknown'}/{name}.pdf",
                "title": title,
                "session": None,
                "venue": short_venue(venue_text, year),
                "year": year,
                "source_url": source_url,
                "_pdf_url": pdf_url,
                "_website": links.get("Website"),
            }
        )
    return records


# ------------------------------------------------------------- PDF resolution

def load_cache(data_dir: Path) -> dict[str, str]:
    """title (lowercased) -> source_url from a previous run's papers.json."""
    path = data_dir / METADATA_FILENAME
    if not path.exists():
        return {}
    records = json.loads(path.read_text())
    return {r["title"].lower(): r["source_url"] for r in records if r.get("source_url")}


def resolve_from_website(rec: dict) -> bool:
    """Use the first arXiv link on the project page, if any."""
    if not rec["_website"]:
        return False
    try:
        src = find_arxiv_link(fetch(rec["_website"], timeout=30))
    except Exception:
        return False
    if not src:
        return False
    rec["source_url"] = src
    rec["_pdf_url"] = arxiv_pdf_for(src)
    time.sleep(0.3)
    return True


def resolve_from_arxiv_api(rec: dict) -> bool:
    """arXiv title search; accept only an exact normalized-title match."""
    src = arxiv_title_lookup(rec["title"])
    if not src:
        return False
    rec["source_url"] = src
    rec["_pdf_url"] = arxiv_pdf_for(src)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs (smoke test)")
    parser.add_argument(
        "--retry-unresolved",
        action="store_true",
        help="Re-attempt papers that previously had no findable PDF (unresolved.json)",
    )
    args = parser.parse_args()

    records = parse_cards(fetch_all_list_pages())
    if not records:
        sys.exit("No publications parsed from the SRL page - has the page changed?")

    data_dir = Path(__file__).resolve().parent / "data"
    cache = load_cache(data_dir)
    unresolved_path = data_dir / "unresolved.json"
    known_failed: set[str] = set()
    if unresolved_path.exists() and not args.retry_unresolved:
        known_failed = {t.lower() for t in json.loads(unresolved_path.read_text())}

    ready, pending, failed = [], [], []
    for rec in records:
        if not rec["_pdf_url"] and rec["title"].lower() in cache:
            rec["source_url"] = cache[rec["title"].lower()]
            rec["_pdf_url"] = arxiv_pdf_for(rec["source_url"])
        if rec["_pdf_url"]:
            ready.append(rec)
        elif rec["title"].lower() in known_failed:
            failed.append(rec)
        else:
            pending.append(rec)
    print(f"{len(records)} publications: {len(ready)} with direct/cached PDF links, "
          f"{len(pending)} to resolve, {len(failed)} known-unresolvable (--retry-unresolved to retry)")

    for i, rec in enumerate(pending, 1):
        if resolve_from_website(rec) or resolve_from_arxiv_api(rec):
            ready.append(rec)
        else:
            failed.append(rec)
        if i % 10 == 0 or i == len(pending):
            print(f"  resolved {i}/{len(pending)} pending ({len(ready)} total with PDFs)")

    ready.sort(key=lambda r: r["file"])
    write_metadata(data_dir, ready)
    unresolved_path.write_text(
        json.dumps(sorted(r["title"] for r in failed), indent=2, ensure_ascii=False) + "\n"
    )
    download_pdfs(ready, data_dir, args.limit)

    if failed:
        print(f"\nSkipped (no findable PDF; recorded in unresolved.json): {len(failed)}")
        for rec in failed:
            print(f"  - {rec['title'][:80]} ({rec['venue']})")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted - resolved papers are cached in papers.json; re-run to resume.")
