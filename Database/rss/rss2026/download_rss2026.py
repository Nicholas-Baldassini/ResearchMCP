#!/usr/bin/env python3
"""Download all RSS 2026 proceedings PDFs into Database/rss/rss2026/data/, by session.

Scrapes https://roboticsconference.org/program/papers/ for paper IDs, sessions,
and titles (the proceedings index for rss22 is not published yet), downloads
each PDF from roboticsproceedings.org into data/<session>/<title>.pdf, and
writes a papers.json catalog (title, session, venue, year, source_url)
consumed by Database/upload.py. Safe to re-run: existing files are skipped.
Use --limit N for a smoke test.
"""

import argparse
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import download_pdfs, fetch, safe_filename, unique_filename, write_metadata

LIST_URL = "https://roboticsconference.org/program/papers/"
PAGE_URL = "https://roboticsconference.org/program/papers/{}/"
PDF_URL = "https://www.roboticsproceedings.org/rss22/p{:03d}.pdf"

ROW_RE = re.compile(
    r'<tr session="([^"]*)">.*?'          # session name
    r'<td[^>]*>(\d+)</td>.*?'             # paper ID
    r'<a href="/program/papers/\d+/">\s*<b>(.*?)</b>',  # title
    re.S,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Only download the first N PDFs (smoke test)")
    args = parser.parse_args()

    page = fetch(LIST_URL)
    papers = [
        (html.unescape(s), int(pid), html.unescape(t).strip())
        for s, pid, t in ROW_RE.findall(page)
    ]
    if not papers:
        sys.exit("No papers found on the RSS 2026 program page - has the page changed?")
    print(f"Found {len(papers)} papers in {len({s for s, _, _ in papers})} sessions")

    used_names: set[str] = set()
    records = []
    for session, pid, title in papers:
        name = unique_filename(f"{safe_filename(session)}/{safe_filename(title)}", used_names)
        records.append(
            {
                "file": f"{name}.pdf",
                "title": title,
                "session": session,
                "venue": "RSS 2026",
                "year": 2026,
                "source_url": PAGE_URL.format(pid),
                "_pdf_url": PDF_URL.format(pid),
            }
        )

    data_dir = Path(__file__).resolve().parent / "data"
    write_metadata(data_dir, records)
    download_pdfs(records, data_dir, args.limit)


if __name__ == "__main__":
    main()
