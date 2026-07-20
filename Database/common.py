#!/usr/bin/env python3
"""Shared helpers for the per-venue download scripts.

Each venue folder (rss/rss2019 ... rss/rss2026, corl/corl2019 ... corl/corl2025,
nvidia/, google/) has a thin download script that uses these helpers to:
  1. Scrape its source site for paper titles + PDF links.
  2. Write a papers.json catalog into <venue>/data/ (title, session, venue,
     year, source_url per file) - consumed later by Database/upload.py.
  3. Download the PDFs into <venue>/data/, skipping files that already exist.

Stdlib only - no pip installs needed. All scripts are safe to re-run.
"""

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

PROCEEDINGS_BASE = "https://www.roboticsproceedings.org"
PMLR_BASE = "https://proceedings.mlr.press"
USER_AGENT = "Mozilla/5.0 (research-corpus fetcher; run manually and politely)"
DOWNLOAD_DELAY_S = 0.5
METADATA_FILENAME = "papers.json"

ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_API_DELAY_S = 3.0  # arXiv's rate-limit guidance
ARXIV_ABS_RE = re.compile(r"https?://arxiv\.org/abs/(\d{4}\.\d{4,5})")

# <a href="p001.html">Title</a> rows on a roboticsproceedings.org index page.
PROCEEDINGS_ROW_RE = re.compile(r'<a href="(p\d+)\.html">(.*?)</a>', re.S)

# CoRL proceedings volumes on PMLR.
CORL_VOLUMES = {2019: 100, 2020: 155, 2021: 164, 2022: 205, 2023: 229, 2024: 270, 2025: 305}


def fetch(url: str, timeout: int = 60) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def clean_title(raw: str) -> str:
    """Strip tags/entities and collapse whitespace in a scraped title."""
    text = html.unescape(re.sub(r"<[^>]+>", "", raw))
    return re.sub(r"\s+", " ", text).strip()


def safe_filename(title: str) -> str:
    title = re.sub(r'[<>:"/\\|?*]', "-", title)
    title = re.sub(r"\s+", " ", title).strip()
    return title[:150]


def unique_filename(name: str, used: set[str]) -> str:
    """Avoid case-insensitive collisions between papers with identical titles."""
    candidate, n = name, 2
    while candidate.lower() in used:
        candidate = f"{name} ({n})"
        n += 1
    used.add(candidate.lower())
    return candidate


def write_metadata(data_dir: Path, records: list[dict]) -> Path:
    """Write the full catalog (public fields only) to <data_dir>/papers.json."""
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / METADATA_FILENAME
    public = [{k: v for k, v in r.items() if not k.startswith("_")} for r in records]
    path.write_text(json.dumps(public, indent=2, ensure_ascii=False) + "\n")
    return path


def download_pdfs(records: list[dict], data_dir: Path, limit: int | None = None) -> None:
    """Download each record's _pdf_url to <data_dir>/<file>, skipping existing.

    A record needs: file (relative path), title, _pdf_url.
    Responses that are not actual PDFs (error pages) count as failures.
    """
    todo = records[:limit] if limit else records
    failed = []
    downloaded = skipped = 0
    for i, rec in enumerate(todo, 1):
        dest = data_dir / rec["file"]
        if dest.exists():
            skipped += 1
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"[{i}/{len(todo)}] {rec['title'][:90]}")
        try:
            req = urllib.request.Request(rec["_pdf_url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                content = resp.read()
            if not content.startswith(b"%PDF"):
                raise ValueError("response is not a PDF")
            dest.write_bytes(content)
            downloaded += 1
        except Exception as e:
            print(f"    FAILED: {rec['_pdf_url']} ({e})", file=sys.stderr)
            dest.unlink(missing_ok=True)
            failed.append(rec)
        time.sleep(DOWNLOAD_DELAY_S)

    print(f"\nDone. downloaded={downloaded} already-present={skipped} failed={len(failed)}")
    print(f"PDFs + {METADATA_FILENAME} under {data_dir.resolve()}")
    if failed:
        print(f"{len(failed)} downloads failed:", file=sys.stderr)
        for rec in failed:
            print(f"  {rec['_pdf_url']}: {rec['title'][:80]}", file=sys.stderr)


# ------------------------------------------------- arXiv-based PDF resolution

def norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def arxiv_pdf_for(source_url: str) -> str:
    """PDF URL for a source_url (arXiv abs pages map to arxiv.org/pdf)."""
    if "arxiv.org/abs/" in source_url:
        return source_url.replace("/abs/", "/pdf/")
    return source_url


def find_arxiv_link(page_html: str) -> str | None:
    """First arXiv abs link on a page (project pages, detail pages)."""
    m = ARXIV_ABS_RE.search(page_html)
    return f"https://arxiv.org/abs/{m.group(1)}" if m else None


def arxiv_title_lookup(title: str) -> str | None:
    """arXiv API title search; accept only an exact normalized-title match.

    Sleeps ARXIV_API_DELAY_S per call - use as a last resort.
    """
    query = urllib.parse.quote(f'ti:"{title.replace(chr(34), " ")}"')
    try:
        xml = fetch(f"{ARXIV_API}?search_query={query}&max_results=5", timeout=30)
    except Exception:
        return None
    finally:
        time.sleep(ARXIV_API_DELAY_S)
    for em in re.finditer(r"<entry>(.*?)</entry>", xml, re.S):
        entry = em.group(1)
        t = re.search(r"<title>(.*?)</title>", entry, re.S)
        i = re.search(r"<id>https?://arxiv\.org/abs/(.+?)(v\d+)?</id>", entry)
        if t and i and norm_title(clean_title(t.group(1))) == norm_title(title):
            return f"https://arxiv.org/abs/{i.group(1)}"
    return None


def scrape_proceedings_volume(year: int) -> list[dict]:
    """Scrape a roboticsproceedings.org volume index into download records.

    RSS volume numbering: RSS 2005 = rss01, so volume = year - 2004.
    The proceedings index has no session/topic info, so session is null and
    PDFs land flat in data/.
    """
    volume = year - 2004
    base = f"{PROCEEDINGS_BASE}/rss{volume:02d}"
    page = fetch(f"{base}/index.html")

    seen_pids: dict[str, str] = {}
    for pid, raw_title in PROCEEDINGS_ROW_RE.findall(page):
        seen_pids.setdefault(pid, clean_title(raw_title))

    used_names: set[str] = set()
    records = []
    for pid, title in seen_pids.items():
        name = unique_filename(safe_filename(title), used_names)
        records.append(
            {
                "file": f"{name}.pdf",
                "title": title,
                "session": None,
                "venue": f"RSS {year}",
                "year": year,
                "source_url": f"{base}/{pid}.html",
                "_pdf_url": f"{base}/{pid}.pdf",
            }
        )
    return records


def scrape_pmlr_volume(volume: int, venue: str, year: int) -> list[dict]:
    """Scrape a proceedings.mlr.press volume index (CoRL etc.) into records.

    Each paper block has a title, an abs page link (used as source_url), and a
    direct "Download PDF" link (hosted on proceedings.mlr.press for older
    volumes, raw.githubusercontent.com for newer ones). No session/topic info,
    so PDFs land flat.
    """
    page = fetch(f"{PMLR_BASE}/v{volume}/")
    used_names: set[str] = set()
    records = []
    for block in re.findall(r'<div class="paper">(.*?)</div>', page, re.S):
        tm = re.search(r'<p class="title">(.*?)</p>', block, re.S)
        pdfs = re.findall(r'href="(https?://[^"]+?\.pdf)"', block)
        pm = next((u for u in pdfs if "supp" not in u.lower()), None)
        am = re.search(r'href="(https?://proceedings\.mlr\.press/[^"]+?\.html)"', block)
        if not (tm and pm):
            continue
        title = clean_title(tm.group(1))
        name = unique_filename(safe_filename(title), used_names)
        records.append(
            {
                "file": f"{name}.pdf",
                "title": title,
                "session": None,
                "venue": venue,
                "year": year,
                "source_url": am.group(1) if am else pm,
                "_pdf_url": pm,
            }
        )
    return records


def _run_venue_year(records: list[dict], label: str, script_dir: Path) -> None:
    parser = argparse.ArgumentParser(
        description=f"Download all {label} proceedings PDFs into {script_dir.name}/data/."
    )
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs (smoke test)")
    args = parser.parse_args()

    if not records:
        sys.exit(f"No papers found on the {label} proceedings index - has the page changed?")
    print(f"Found {len(records)} papers for {label}")

    data_dir = script_dir / "data"
    write_metadata(data_dir, records)
    download_pdfs(records, data_dir, args.limit)


def run_rss_year(year: int, script_dir: Path) -> None:
    """Entry point for the rss20XX download scripts (proceedings-based years)."""
    _run_venue_year(scrape_proceedings_volume(year), f"RSS {year}", script_dir)


def run_corl_year(year: int, script_dir: Path) -> None:
    """Entry point for the corl20XX download scripts (PMLR volumes)."""
    volume = CORL_VOLUMES[year]
    _run_venue_year(scrape_pmlr_volume(volume, f"CoRL {year}", year), f"CoRL {year}", script_dir)
