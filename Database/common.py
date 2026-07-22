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
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PROCEEDINGS_BASE = "https://www.roboticsproceedings.org"
PMLR_BASE = "https://proceedings.mlr.press"
USER_AGENT = "Mozilla/5.0 (research-corpus fetcher; run manually and politely)"
METADATA_FILENAME = "papers.json"

# Parallel download tuning. Downloads to DIFFERENT hosts run concurrently;
# requests to the SAME host are spaced by a per-host minimum interval so no
# single server sees a burst. arXiv gets a wider gap per their guidance.
DOWNLOAD_WORKERS = 12
DEFAULT_HOST_INTERVAL_S = 0.5
HOST_INTERVALS_S = {"arxiv.org": 1.0, "export.arxiv.org": 3.0}

# Per-thread log colors (ANSI), cycled by worker index; red is reserved for
# FAILED lines. Colors are emitted only when the stream is a real terminal.
_THREAD_COLORS = [
    "\033[36m",  # cyan
    "\033[32m",  # green
    "\033[33m",  # yellow
    "\033[35m",  # magenta
    "\033[34m",  # blue
    "\033[37m",  # white
    "\033[96m",  # bright cyan
    "\033[92m",  # bright green
    "\033[93m",  # bright yellow
    "\033[95m",  # bright magenta
    "\033[94m",  # bright blue
    "\033[90m",  # gray
]
_RED = "\033[31m"
_RESET = "\033[0m"


def _thread_color(worker: str, stream) -> str:
    """Stable ANSI color for a worker tag like 'dl_3@host'; '' when not a TTY."""
    if not stream.isatty():
        return ""
    m = re.search(r"(\d+)", worker)
    idx = int(m.group(1)) if m else 0
    return _THREAD_COLORS[idx % len(_THREAD_COLORS)]

GREEN, YELLOW, RED, DIM, BOLD = "32", "33", "31", "2", "1"

# 256-color ramp red -> orange -> yellow -> yellow-green -> green.
GRADIENT_256 = [196, 202, 208, 214, 220, 226, 190, 154, 118, 82, 46]


def tint(code: str, text: str) -> str:
    """ANSI-color text; plain when piped or NO_COLOR is set."""
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


def gradient(frac: float) -> str:
    """ANSI 256-color code along the red->yellow->green ramp for frac in 0..1."""
    idx = max(0, min(len(GRADIENT_256) - 1, round(frac * (len(GRADIENT_256) - 1))))
    return f"38;5;{GRADIENT_256[idx]}"


ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_API_DELAY_S = 3.0  # arXiv's rate-limit guidance
ARXIV_ABS_RE = re.compile(r"https?://arxiv\.org/abs/(\d{4}\.\d{4,5})")

# <a href="p001.html">Title</a> rows on a roboticsproceedings.org index page.
PROCEEDINGS_ROW_RE = re.compile(r'<a href="(p\d+)\.html">(.*?)</a>', re.S)

# CoRL proceedings volumes on PMLR.
CORL_VOLUMES = {2019: 100, 2020: 155, 2021: 164, 2022: 205, 2023: 229, 2024: 270, 2025: 305}

# L4DC (Learning for Dynamics & Control) volumes on PMLR; first edition 2020.
L4DC_VOLUMES = {2020: 120, 2021: 144, 2022: 168, 2023: 211, 2024: 242, 2025: 283}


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


class _HostThrottle:
    """Spaces out request starts per host across download threads."""

    def __init__(self) -> None:
        self._registry_lock = threading.Lock()
        self._host_locks: dict[str, threading.Lock] = {}
        self._next_ok: dict[str, float] = {}

    def wait(self, url: str) -> None:
        host = urllib.parse.urlsplit(url).netloc.lower()
        interval = HOST_INTERVALS_S.get(host.removeprefix("www."), DEFAULT_HOST_INTERVAL_S)
        with self._registry_lock:
            host_lock = self._host_locks.setdefault(host, threading.Lock())
        with host_lock:  # held while sleeping: serializes request STARTS per host
            delay = self._next_ok.get(host, 0.0) - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self._next_ok[host] = time.monotonic() + interval


def _download_one(rec: dict, data_dir: Path, throttle: _HostThrottle) -> None:
    # Stamp who/where/how-long onto the record so the completion log line
    # (printed by the main thread) can show which worker did what.
    host = urllib.parse.urlsplit(rec["_pdf_url"]).netloc.lower().removeprefix("www.")
    rec["_worker"] = f"{threading.current_thread().name}@{host}"
    dest = data_dir / rec["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    throttle.wait(rec["_pdf_url"])
    start = time.monotonic()
    req = urllib.request.Request(rec["_pdf_url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:
        content = resp.read()
    rec["_secs"] = time.monotonic() - start
    if not content.startswith(b"%PDF"):
        raise ValueError("response is not a PDF")
    # Write to a temp file then rename so an abort never leaves a partial PDF.
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(content)
    os.replace(tmp, dest)


def download_pdfs(
    records: list[dict],
    data_dir: Path,
    limit: int | None = None,
    workers: int = DOWNLOAD_WORKERS,
) -> None:
    """Download each record's _pdf_url to <data_dir>/<file>, skipping existing.

    A record needs: file (relative path), title, _pdf_url.
    Responses that are not actual PDFs (error pages) count as failures.
    Downloads run on a thread pool; per-host request spacing keeps it polite.

    Graceful shutdown: the first Ctrl-C cancels everything still queued and
    waits for in-flight downloads to land (writes are temp-file + rename, so
    no partial PDF is ever kept); a second Ctrl-C aborts immediately. Either
    way re-running the same command resumes where it left off.
    """
    todo = records[:limit] if limit else records
    pending = [rec for rec in todo if not (data_dir / rec["file"]).exists()]
    skipped = len(todo) - len(pending)
    total = len(pending)
    failed: list[dict] = []
    done = downloaded = 0
    interrupted = False
    throttle = _HostThrottle()

    if data_dir.is_dir():  # leftovers from a previous hard abort
        for stray in data_dir.rglob("*.part"):
            stray.unlink(missing_ok=True)

    n_workers = max(1, min(workers, total)) if total else 0
    if total:
        print(f"Downloading {total} PDFs with {n_workers} threads (dl_0 .. dl_{n_workers - 1})")

    pool = ThreadPoolExecutor(max_workers=max(1, workers), thread_name_prefix="dl")
    futures = {pool.submit(_download_one, rec, data_dir, throttle): rec for rec in pending}
    accounted: set = set()

    def account(fut) -> None:
        nonlocal done, downloaded
        accounted.add(fut)
        rec = futures[fut]
        done += 1
        worker = rec.get("_worker", "dl-?")
        secs = f" {rec['_secs']:.1f}s" if "_secs" in rec else ""
        try:
            fut.result()
            downloaded += 1
            color = _thread_color(worker, sys.stdout)
            reset = _RESET if color else ""
            print(f"{color}[{done}/{total}] [{worker}{secs}] {rec['title'][:80]}{reset}")
        except Exception as e:
            (data_dir / rec["file"]).unlink(missing_ok=True)
            color = _thread_color(worker, sys.stderr)
            red = _RED if sys.stderr.isatty() else ""
            reset = _RESET if (color or red) else ""
            print(
                f"{color}[{done}/{total}] [{worker}{secs}]{reset} "
                f"{red}FAILED: {rec['_pdf_url']} ({e}){reset}",
                file=sys.stderr,
            )
            failed.append(rec)

    try:
        try:
            for fut in as_completed(futures):
                account(fut)
        except KeyboardInterrupt:
            interrupted = True
            cancelled = sum(1 for f in futures if f.cancel())
            remaining = [f for f in futures if not f.cancelled() and f not in accounted]
            print(
                f"\nInterrupted - cancelled {cancelled} queued downloads; "
                f"waiting for {len(remaining)} in flight (Ctrl-C again to abort now)...",
                file=sys.stderr,
            )
            try:
                for fut in remaining:
                    account(fut)
            except KeyboardInterrupt:
                print(
                    "\nAborted - in-flight downloads discarded (no partial PDFs are kept).",
                    file=sys.stderr,
                )
                pool.shutdown(wait=False, cancel_futures=True)
                os._exit(130)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    status = "Interrupted" if interrupted else "Done"
    tail = f" not-attempted={total - done}" if interrupted else ""
    print(f"\n{status}. downloaded={downloaded} already-present={skipped} failed={len(failed)}{tail}")
    print(f"PDFs + {METADATA_FILENAME} under {data_dir.resolve()}")
    if failed:
        print(f"{len(failed)} downloads failed:", file=sys.stderr)
        for rec in failed:
            print(f"  {rec['_pdf_url']}: {rec['title'][:80]}", file=sys.stderr)
    if interrupted:
        print("Re-run the same command to resume where it left off.")
        sys.exit(130)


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
    parser.add_argument(
        "--workers", type=int, default=DOWNLOAD_WORKERS,
        help=f"Concurrent downloads (default {DOWNLOAD_WORKERS}); use 1 for the old serial behavior",
    )
    args = parser.parse_args()

    if not records:
        sys.exit(f"No papers found on the {label} proceedings index - has the page changed?")
    print(f"Found {len(records)} papers for {label}")

    data_dir = script_dir / "data"
    write_metadata(data_dir, records)
    download_pdfs(records, data_dir, args.limit, workers=args.workers)


S2_BULK_URL = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"


def fetch_json(url: str, attempts: int = 5) -> dict:
    """GET JSON with backoff — the Semantic Scholar API rate-limits a shared pool."""
    for attempt in range(attempts):
        try:
            return json.loads(fetch(url, timeout=60))
        except Exception:
            if attempt == attempts - 1:
                raise
            time.sleep(5 * (attempt + 1))


# Robotics/policy-learning slice of the big ML venues (NeurIPS, ICML, ICLR):
# S2 bulk-search boolean query matched against title + abstract. Broad on
# purpose - world-model / model-based-RL methods papers are kept even when
# they evaluate on games or sim only, since the methods transfer to robots.
ROBOT_POLICY_QUERY = (
    'robot* | manipulation | locomotion | teleoperation | "policy learning" | '
    '"imitation learning" | "world model" | "latent dynamics" | '
    '"model-based reinforcement learning"'
)


def scrape_s2_venue(
    venue: str, year: int, label: str | None = None, query: str | None = None
) -> list[dict]:
    """List a paywalled venue's papers (ICRA, IROS, RA-L, ...) via Semantic Scholar.

    Publisher PDFs (IEEE Xplore, SAGE, AAAS) are subscription-only and those
    sites forbid bulk scraping, so titles come from Semantic Scholar's index of
    the venue and a paper is kept only when an open copy exists: its arXiv
    preprint (preferred) or another open-access PDF known to S2. Paywalled-only
    papers are skipped, with a count printed at the end.

    `venue` is the S2 venue query string; `label` (default "<venue> <year>")
    is the short venue tag stored in the DB, e.g. "RA-L 2024". `query` is an
    optional S2 boolean keyword filter (title+abstract) - used to take only
    the robotics/policy slice of broad ML venues (see ROBOT_POLICY_QUERY).
    """
    label = label or f"{venue} {year}"
    base = (
        f"{S2_BULK_URL}?query={urllib.parse.quote(query or '')}"
        f"&venue={urllib.parse.quote(venue)}&year={year}"
        f"&fields=title,openAccessPdf,externalIds"
    )
    used_names: set[str] = set()
    seen_titles: set[str] = set()
    records, skipped, token = [], 0, None
    while True:
        data = fetch_json(base + (f"&token={token}" if token else ""))
        for p in data.get("data", []):
            title = clean_title(p.get("title") or "")
            if not title or title.lower() in seen_titles:
                continue
            seen_titles.add(title.lower())
            arxiv_id = (p.get("externalIds") or {}).get("ArXiv")
            oa_url = ((p.get("openAccessPdf") or {}).get("url") or "").strip()
            if arxiv_id:
                source_url = f"https://arxiv.org/abs/{arxiv_id}"
                pdf_url = f"https://arxiv.org/pdf/{arxiv_id}"
            elif oa_url:
                source_url = pdf_url = oa_url
            else:
                skipped += 1
                continue
            name = unique_filename(safe_filename(title), used_names)
            records.append(
                {
                    "file": f"{name}.pdf",
                    "title": title,
                    "session": None,
                    "venue": label,
                    "year": year,
                    "source_url": source_url,
                    "_pdf_url": pdf_url,
                }
            )
        token = data.get("token")
        if not token:
            break
        time.sleep(1.5)
    if skipped:
        print(f"{label}: skipping {skipped} papers with no open-access copy (IEEE-only)")
    return records


def _run_gracefully(label: str, body) -> None:
    """Turn a Ctrl-C during the scrape phase into a clean exit, no traceback.

    (Interrupts during the download phase are handled inside download_pdfs,
    which exits via SystemExit - that passes straight through this handler.)
    """
    try:
        body()
    except KeyboardInterrupt:
        print(f"\nInterrupted while fetching the {label} listing - re-run to start over.", file=sys.stderr)
        sys.exit(130)


def run_rss_year(year: int, script_dir: Path) -> None:
    """Entry point for the rss20XX download scripts (proceedings-based years)."""
    label = f"RSS {year}"
    _run_gracefully(label, lambda: _run_venue_year(scrape_proceedings_volume(year), label, script_dir))


def run_corl_year(year: int, script_dir: Path) -> None:
    """Entry point for the corl20XX download scripts (PMLR volumes)."""
    label = f"CoRL {year}"
    volume = CORL_VOLUMES[year]
    _run_gracefully(label, lambda: _run_venue_year(scrape_pmlr_volume(volume, label, year), label, script_dir))


def run_s2_venue_year(
    venue: str,
    year: int,
    script_dir: Path,
    label: str | None = None,
    query: str | None = None,
) -> None:
    """Entry point for the S2-backed venue scripts (icra, iros, ral, tro, ...).

    Pass query=ROBOT_POLICY_QUERY to take only the robotics/policy slice of a
    broad ML venue (neurips, iclr, icml).
    """
    label = f"{label or venue} {year}"
    _run_gracefully(
        label,
        lambda: _run_venue_year(scrape_s2_venue(venue, year, label, query), label, script_dir),
    )


def run_l4dc_year(year: int, script_dir: Path) -> None:
    """Entry point for the l4dc20XX download scripts (PMLR volumes)."""
    label = f"L4DC {year}"
    volume = L4DC_VOLUMES[year]
    _run_gracefully(label, lambda: _run_venue_year(scrape_pmlr_volume(volume, label, year), label, script_dir))
