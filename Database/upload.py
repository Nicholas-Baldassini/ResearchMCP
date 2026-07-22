#!/usr/bin/env python3
"""Upload research-paper PDFs to Supabase: rows + chunk embeddings + original PDFs.

Point it at a venue's data directory (e.g. Database/rss/rss2025/data). If the
download script left a papers.json catalog there, each paper's title, session,
venue, year, and source_url come from it; otherwise pass --venue/--year.

For each PDF this script:
  1. Skips it if already uploaded (matched by content hash OR relative path) -
     but still backfills venue/year/source_url from papers.json onto the row.
  2. Extracts text, derives the abstract and a normalized category
     ("Imitation learning 2" -> "Imitation learning").
  3. Chunks (~800 tokens) and embeds with OpenAI text-embedding-3-small (1024d).
  4. Uploads the original PDF to the Supabase Storage bucket ("paper-pdfs").
  5. Inserts the paper row (with pdf_storage_path + file_sha256) and its chunks.

Usage:
    python Database/upload.py Database/rss/rss2025/data --limit 3   # smoke test
    python Database/upload.py Database/rss/rss2025/data             # full upload
    python Database/upload.py <dir> --venue "RSS 2026" --year 2026  # no papers.json
"""

import argparse
import hashlib
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fitz  # PyMuPDF
import tiktoken
from dotenv import load_dotenv
from openai import OpenAI
from supabase import Client, create_client

from common import _RED, _RESET, _thread_color, BOLD, DIM, RED, gradient, tint

ROOT = Path(__file__).resolve().parent.parent
METADATA_FILENAME = "papers.json"

EMBED_MODEL = "text-embedding-3-small"
EMBED_DIMS = 1024
CHUNK_TOKENS = 800
CHUNK_OVERLAP_TOKENS = 150
EMBED_BATCH_SIZE = 100
ABSTRACT_MAX_CHARS = 2500
STORAGE_BUCKET = "paper-pdfs"

# Papers processed concurrently. Most per-paper time is network waits (OpenAI
# embedding call, storage upload, row inserts), so threads overlap well; the
# OpenAI and Supabase clients are httpx-based and thread-safe.
UPLOAD_WORKERS = 8

# Chunk inserts update the HNSW vector index, which is expensive and contends
# under concurrency - unbounded parallel inserts blow Postgres' statement
# timeout (error 57014). Keep insert statements small and allow only a few in
# flight at once; everything else (embedding, storage, parsing) stays parallel.
CHUNK_INSERT_BATCH = 50
_DB_WRITE_GATE = threading.BoundedSemaphore(2)

# Supabase Storage rejects uploads over its per-file limit (default 50MB) with
# HTTP 413. Oversized papers are still fully indexed (text/chunks/embeddings);
# only the archived-PDF copy is skipped, and it is backfilled automatically on
# a later run if the limit is raised (Dashboard -> Storage settings, then
# STORAGE_MAX_MB=<new limit> in .env to match).
STORAGE_MAX_BYTES = int(os.environ.get("STORAGE_MAX_MB", "50")) * 1024 * 1024

ENC = tiktoken.get_encoding("cl100k_base")


# ---------------------------------------------------------------- PDF parsing

def extract_text(pdf_bytes: bytes) -> tuple[str, int]:
    """Return (full_text, num_pages)."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        pages = [page.get_text("text") for page in doc]
        return "\n".join(pages), len(pages)


def clean_text(text: str) -> str:
    # Null bytes and other control chars break Postgres text columns.
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    text = text.replace("­", "")               # soft hyphens
    text = re.sub(r"-\n(?=[a-z])", "", text)   # rejoin hyphenated line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_abstract(text: str) -> str:
    """Heuristic: text between 'Abstract' and 'Introduction' near the start."""
    head = text[:8000]
    # \u2014 is the em dash, which often follows "Abstract" headings in PDF text
    m = re.search(r"\babstract\b[\s:\u2014-]*", head, re.IGNORECASE)
    if m:
        rest = head[m.end():]
        end = re.search(r"\n\s*(?:[1IX][\.\s]+)?introduction\b", rest, re.IGNORECASE)
        abstract = rest[: end.start()] if end else rest
        abstract = " ".join(abstract.split())
        if len(abstract) > 100:
            return abstract[:ABSTRACT_MAX_CHARS]
    # Fallback: first chunk of body text.
    return " ".join(head.split())[:1200]


def strip_references(text: str) -> str:
    """Drop the references section from chunkable text (kept in full_text)."""
    matches = list(re.finditer(r"\n\s*references\s*\n", text, re.IGNORECASE))
    if matches:
        last = matches[-1]
        if last.start() > len(text) * 0.5:
            return text[: last.start()]
    return text


def normalize_category(session: str | None) -> str | None:
    """'Imitation learning 3' -> 'Imitation learning'; 'HRI' -> 'HRI'."""
    if not session:
        return None
    return re.sub(r"\s*\d+$", "", session).strip() or None


# ------------------------------------------------------------------- Chunking

def chunk_text(text: str) -> list[str]:
    """Token-based chunks with overlap, preferring paragraph boundaries."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        ptokens = len(ENC.encode(para))
        if ptokens > CHUNK_TOKENS:
            # Oversized paragraph: hard-split by tokens.
            if current:
                chunks.append("\n\n".join(current))
                current, current_tokens = [], 0
            ids = ENC.encode(para)
            step = CHUNK_TOKENS - CHUNK_OVERLAP_TOKENS
            for i in range(0, len(ids), step):
                chunks.append(ENC.decode(ids[i : i + CHUNK_TOKENS]))
                if i + CHUNK_TOKENS >= len(ids):
                    break
            continue
        if current_tokens + ptokens > CHUNK_TOKENS and current:
            chunks.append("\n\n".join(current))
            # Overlap: carry the tail of the previous chunk forward.
            tail_ids = ENC.encode(chunks[-1])[-CHUNK_OVERLAP_TOKENS:]
            current = [ENC.decode(tail_ids)]
            current_tokens = len(tail_ids)
        current.append(para)
        current_tokens += ptokens

    if current:
        chunks.append("\n\n".join(current))
    return [c for c in chunks if len(c.strip()) > 80]


# ----------------------------------------------------------------- Embeddings

def embed_texts(client: OpenAI, texts: list[str]) -> list[list[float]]:
    """Embed texts in batches with simple retry."""
    out: list[list[float]] = []
    for i in range(0, len(texts), EMBED_BATCH_SIZE):
        batch = texts[i : i + EMBED_BATCH_SIZE]
        for attempt in range(4):
            try:
                resp = client.embeddings.create(
                    model=EMBED_MODEL, input=batch, dimensions=EMBED_DIMS
                )
                out.extend(d.embedding for d in resp.data)
                break
            except Exception as e:  # rate limits / transient errors
                if attempt == 3:
                    raise
                wait = 2 ** (attempt + 1)
                print(f"  embed error ({e.__class__.__name__}), retrying in {wait}s...")
                time.sleep(wait)
    return out


# -------------------------------------------------------------------- Storage

def ensure_bucket(sb: Client) -> None:
    try:
        sb.storage.create_bucket(STORAGE_BUCKET, options={"public": False})
        print(f"Created storage bucket '{STORAGE_BUCKET}'")
    except Exception:
        pass  # already exists


def storage_key_for(source_path: str) -> str:
    """Sanitize a relative path into a safe storage object key."""
    key = re.sub(r"[^A-Za-z0-9._/-]+", "_", source_path)
    return re.sub(r"_{2,}", "_", key)


def upload_pdf(sb: Client, pdf_bytes: bytes, source_path: str) -> str:
    key = storage_key_for(source_path)
    sb.storage.from_(STORAGE_BUCKET).upload(
        path=key,
        file=pdf_bytes,
        file_options={"content-type": "application/pdf", "upsert": "true"},
    )
    return key


# ------------------------------------------------------------------ Metadata

def load_metadata(base_dir: Path) -> dict[str, dict]:
    """Map relative file path -> catalog record from papers.json, if present."""
    path = base_dir / METADATA_FILENAME
    if not path.exists():
        return {}
    return {rec["file"]: rec for rec in json.loads(path.read_text())}


# ------------------------------------------------------------------ Uploading

def upload_paper(
    sb: Client,
    oa: OpenAI,
    pdf_path: Path,
    base_dir: Path,
    meta: dict | None,
    fallback_venue: str | None,
    fallback_year: int | None,
    force: bool,
) -> str:
    source_path = str(pdf_path.relative_to(base_dir))

    # papers.json (written by the download scripts) is authoritative; the
    # filename/folder-derived values only cover PDFs it doesn't know about.
    meta = meta or {}
    title = meta.get("title") or pdf_path.stem
    if "session" in meta:
        session = meta["session"]
    else:
        session = pdf_path.parent.name if pdf_path.parent != base_dir else None
    category = normalize_category(session)
    venue = meta.get("venue") or fallback_venue
    year = meta.get("year") or fallback_year
    source_url = meta.get("source_url")
    if not venue:
        return "failed (no venue: add papers.json or pass --venue/--year)"

    pdf_bytes = pdf_path.read_bytes()
    file_sha256 = hashlib.sha256(pdf_bytes).hexdigest()

    # Duplicate detection: same content (hash) or same relative path. Fetch the
    # metadata fields too so the backfill below only writes when something
    # actually changed.
    meta_fields = "id, title, venue, year, session, category, source_url, pdf_storage_path"
    by_hash = (
        sb.table("papers").select(meta_fields).eq("file_sha256", file_sha256).execute().data
    )
    by_path = (
        sb.table("papers").select(meta_fields).eq("source_path", source_path).execute().data
    )
    existing = {row["id"]: row for row in by_hash + by_path}
    existing_ids = set(existing)
    # Self-heal: a hard abort can leave a paper row without its chunks.
    # Treat those as not-uploaded so they are replaced instead of skipped.
    incomplete = any(
        not sb.table("chunks").select("id").eq("paper_id", paper_id).limit(1).execute().data
        for paper_id in existing_ids
    )
    if existing_ids and incomplete and not force:
        force = True  # replace the incomplete row(s) below
    if existing_ids and not force:
        # Backfill the archived PDF for rows stored without one (uploaded while
        # the file exceeded the storage limit, before the limit was raised).
        missing_pdf = [pid for pid, row in existing.items() if not row.get("pdf_storage_path")]
        if missing_pdf and len(pdf_bytes) <= STORAGE_MAX_BYTES:
            try:
                key = upload_pdf(sb, pdf_bytes, source_path)
                for paper_id in missing_pdf:
                    sb.table("papers").update({"pdf_storage_path": key}).eq("id", paper_id).execute()
                return "skipped (already uploaded; archived pdf backfilled)"
            except Exception:
                pass  # still over the real limit or transient - stays text-only
        if meta:  # backfill venue/year/source_url onto rows uploaded before papers.json
            updates = {
                k: v
                for k, v in {
                    "title": meta.get("title"),
                    "venue": meta.get("venue"),
                    "year": meta.get("year"),
                    "session": meta.get("session"),
                    "category": normalize_category(meta.get("session")),
                    "source_url": source_url,
                }.items()
                if v is not None
            }
            # Only write rows where a field actually differs.
            stale_ids = [
                pid for pid, row in existing.items()
                if any(row.get(k) != v for k, v in updates.items())
            ]
            if updates and stale_ids:
                for paper_id in stale_ids:
                    sb.table("papers").update(updates).eq("id", paper_id).execute()
                return "skipped (already uploaded; metadata refreshed)"
        return "skipped (already uploaded)"
    for paper_id in existing_ids:  # --force: replace
        sb.table("papers").delete().eq("id", paper_id).execute()

    raw, num_pages = extract_text(pdf_bytes)
    text = clean_text(raw)
    if len(text) < 500:
        print(f"  WARNING: little extractable text in {source_path}, skipping")
        return "failed"

    abstract = extract_abstract(text)
    chunks = chunk_text(strip_references(text))
    if not chunks:
        print(f"  WARNING: no chunks produced for {source_path}, skipping")
        return "failed"

    # Embed all chunks plus the abstract in one pass.
    embeddings = embed_texts(oa, chunks + [abstract])
    chunk_embeddings, abstract_embedding = embeddings[:-1], embeddings[-1]

    # All-or-nothing: if any write below fails, remove everything already
    # written for this paper (chunks cascade-delete with the paper row).
    pdf_storage_path = None
    paper_id = None
    try:
        # Original PDF -> storage bucket, key recorded on the row below.
        # Oversized PDFs (and runtime 413s) are indexed without an archived
        # copy rather than failing the whole paper.
        if len(pdf_bytes) <= STORAGE_MAX_BYTES:
            try:
                pdf_storage_path = upload_pdf(sb, pdf_bytes, source_path)
            except Exception as e:
                if "413" not in str(e) and "maximum allowed size" not in str(e):
                    raise

        paper = (
            sb.table("papers")
            .insert(
                {
                    "title": title,
                    "venue": venue,
                    "session": session,
                    "category": category,
                    "year": year,
                    "source_path": source_path,
                    "source_url": source_url,
                    "file_sha256": file_sha256,
                    "pdf_storage_path": pdf_storage_path,
                    "abstract": abstract,
                    "full_text": text,
                    "num_pages": num_pages,
                    "abstract_embedding": abstract_embedding,
                }
            )
            .execute()
            .data[0]
        )
        paper_id = paper["id"]

        rows = [
            {
                "paper_id": paper_id,
                "chunk_index": i,
                "content": content,
                "embedding": emb,
            }
            for i, (content, emb) in enumerate(zip(chunks, chunk_embeddings))
        ]
        for i in range(0, len(rows), CHUNK_INSERT_BATCH):
            batch = rows[i : i + CHUNK_INSERT_BATCH]
            for attempt in range(3):
                try:
                    with _DB_WRITE_GATE:
                        sb.table("chunks").insert(batch).execute()
                    break
                except Exception as e:
                    # A timed-out statement is rolled back whole, so retry is safe.
                    if attempt == 2 or "57014" not in str(e):
                        raise
                    time.sleep(2 * (attempt + 1))
    except Exception:
        if paper_id is not None:
            try:
                sb.table("papers").delete().eq("id", paper_id).execute()
            except Exception as cleanup_err:
                print(f"  cleanup failed (paper row {paper_id}): {cleanup_err}")
        if pdf_storage_path is not None:
            try:
                sb.storage.from_(STORAGE_BUCKET).remove([pdf_storage_path])
            except Exception as cleanup_err:
                print(f"  cleanup failed (storage {pdf_storage_path}): {cleanup_err}")
        raise

    note = "" if pdf_storage_path else " [pdf too large - indexed without archived copy]"
    return f"ok ({len(chunks)} chunks, {num_pages} pages, category={category}){note}"


def discover_data_dirs() -> list[Path]:
    """All venue data directories (Database/<venue>/data, Database/<family>/<venue>/data)."""
    db_dir = Path(__file__).resolve().parent
    dirs = list(db_dir.glob("*/data")) + list(db_dir.glob("*/*/data"))
    return sorted(d for d in dirs if d.is_dir())


def count_uploaded(sb: Client, source_paths: list[str]) -> int:
    """How many of these local papers are already in the papers table.

    Matched by source_path (the same key upload_paper dedupes on), queried in
    chunks so venues with thousands of PDFs stay within URL limits.
    """
    total = 0
    for i in range(0, len(source_paths), 200):
        res = (
            sb.table("papers")
            .select("id", count="exact")
            .in_("source_path", source_paths[i : i + 200])
            .limit(1)
            .execute()
        )
        total += res.count or 0
    return total


# Color helpers (tint, gradient, BOLD/DIM/RED, ...) live in common.py so the
# stdlib-only download orchestrator can share them.


class ProgressBar:
    """Bottom-pinned overall progress bar; log lines scroll above it.

    Every log line goes through .log(), which clears the bar line, prints the
    log line, and redraws the bar - so the bar stays put at the bottom while
    normal output piles up above. Disabled automatically when not a TTY.
    """

    WIDTH = 36
    # Priors used until enough samples of each kind have been observed.
    DEFAULT_SKIP_S = 0.25
    DEFAULT_UPLOAD_S = 8.0

    def __init__(self, total: int, expected_uploads: int = 0) -> None:
        self.total = max(1, total)
        # Fast skips and slow real uploads have wildly different per-item
        # times, so the ETA tracks the two categories separately and weights
        # the REMAINING mix (known from the planning pass) accordingly.
        self.expected_uploads = min(expected_uploads, self.total)
        self.done = 0
        self.cat_done = {"skip": 0, "upload": 0}
        self.cat_secs = {"skip": 0.0, "upload": 0.0}
        self.start = time.monotonic()
        self.enabled = sys.stdout.isatty()
        self.visible = False

    def _eta(self) -> str:
        if not 0 < self.done < self.total:
            return ""
        avg = {
            "skip": (self.cat_secs["skip"] / self.cat_done["skip"])
            if self.cat_done["skip"] else self.DEFAULT_SKIP_S,
            "upload": (self.cat_secs["upload"] / self.cat_done["upload"])
            if self.cat_done["upload"] else self.DEFAULT_UPLOAD_S,
        }
        remaining = self.total - self.done
        rem_upload = min(remaining, max(0, self.expected_uploads - self.cat_done["upload"]))
        rem_skip = remaining - rem_upload
        done_weight = (
            self.cat_done["skip"] * avg["skip"] + self.cat_done["upload"] * avg["upload"]
        )
        rem_weight = rem_skip * avg["skip"] + rem_upload * avg["upload"]
        if done_weight <= 0:
            return ""
        secs = (time.monotonic() - self.start) * rem_weight / done_weight
        if secs >= 3600:
            return f" ETA {int(secs // 3600)}h{int(secs % 3600 // 60):02d}m"
        return f" ETA {int(secs // 60)}m{int(secs % 60):02d}s"

    def _render(self) -> str:
        frac = min(1.0, self.done / self.total)
        filled = round(frac * self.WIDTH)
        bar = "█" * filled + "░" * (self.WIDTH - filled)
        return tint(gradient(frac), f"{bar} {self.done}/{self.total} {frac:.0%}{self._eta()}")

    def draw(self) -> None:
        if not self.enabled:
            return
        sys.stdout.write("\r\033[2K" + self._render())
        sys.stdout.flush()
        self.visible = True

    def log(self, line: str, stream=sys.stdout) -> None:
        if self.visible:
            sys.stdout.write("\r\033[2K")
            sys.stdout.flush()
        print(line, file=stream)
        stream.flush()
        self.draw()

    def advance(self, kind: str = "upload", secs: float = 0.0) -> None:
        self.done += 1
        cat = "skip" if kind == "skip" else "upload"  # failures count as uploads
        self.cat_done[cat] += 1
        self.cat_secs[cat] += secs
        self.draw()

    def close(self) -> None:
        if self.visible:
            sys.stdout.write("\r\033[2K")
            sys.stdout.flush()
        self.visible = False


def print_venue_listing() -> None:
    """List venues: uploaded vs the venue's full catalog vs downloaded locally.

    The total comes from papers.json, which every download run writes with the
    venue's FULL catalog (even under --limit) - so totals appear once a venue's
    download script has run at least once. Counts are colored on a
    red->yellow->green gradient by upload progress.
    """
    load_dotenv(ROOT / ".env")
    sb = None
    if os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        try:
            sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
        except Exception:
            sb = None

    script = sys.argv[0] or "Database/upload.py"
    print("Specify which venue to upload - or 'all' to upload everything pending:")
    sum_uploaded = sum_known = sum_local = 0
    any_unknown = False
    for d in discover_data_dirs():
        paths = sorted(str(p.relative_to(d)) for p in d.rglob("*.pdf"))
        known = len(load_metadata(d)) or None
        notes = "" if known else tint(RED, "  [no papers.json]")
        uploaded = None
        if sb is not None:
            try:
                uploaded = count_uploaded(sb, paths)
            except Exception:
                uploaded = None
        denom = known if known else len(paths)
        sum_local += len(paths)
        sum_known += denom
        if uploaded is None:
            any_unknown = True
            status = tint(DIM, f"{'?':>4}/{denom:<4} uploaded, {len(paths)} downloaded")
        else:
            sum_uploaded += uploaded
            frac = uploaded / denom if denom else 1.0
            status = tint(gradient(frac), f"{uploaded:>4}/{denom:<4} uploaded, {len(paths)} downloaded")
        print(f"  python {script} {tint(BOLD, f'{d.parent.name:<9}')} ({status}){notes}")
    if sb is None:
        print(tint(DIM, "(fill SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY in .env to see uploaded counts)"))
    elif sum_known and not any_unknown:
        left = sum_known - sum_uploaded
        not_downloaded = sum_known - sum_local
        frac = sum_uploaded / sum_known
        line = tint(gradient(frac), f"{sum_uploaded}/{sum_known} uploaded ({frac:.0%})")
        extra = f", of which {not_downloaded} not yet downloaded" if not_downloaded > 0 else ""
        print(f"\nOverall: {line} - {left} left{extra}")


def resolve_directory(arg: str) -> Path:
    """Turn the CLI argument into a data directory, regardless of the CWD.

    Accepts a bare venue name like "rss2026"/"nvidia", or a path (the data dir
    itself or its venue folder) relative to the CWD, the repo root, or
    Database/.
    """
    db_dir = Path(__file__).resolve().parent
    for cand in (Path(arg), db_dir.parent / arg, db_dir / arg):
        if cand.is_dir():
            base_dir = cand.resolve()
            # Allow the venue folder itself (…/rss2025) instead of its data/.
            if base_dir.name != "data" and (base_dir / "data").is_dir() and not (base_dir / METADATA_FILENAME).exists():
                base_dir = base_dir / "data"
            return base_dir
    # Bare venue name: find its folder anywhere under Database/.
    matches = [d for d in discover_data_dirs() if d.parent.name == arg]
    if len(matches) != 1:
        sys.exit(f"'{arg}' is not a directory or a known venue (run with no argument to list venues)")
    return matches[0]


def upload_venue(
    oa: OpenAI, base_dir: Path, args, thread_sb, progress: "ProgressBar | None" = None
) -> dict:
    """Upload one venue's data directory. Returns ok/skipped/failed counts."""

    def log(line: str, stream=sys.stdout) -> None:
        if progress is not None:
            progress.log(line, stream)
        else:
            print(line, file=stream)

    metadata = load_metadata(base_dir)
    if metadata:
        log(f"Loaded {METADATA_FILENAME} with {len(metadata)} entries")
    elif not (args.venue and args.year):
        sys.exit(f"No {METADATA_FILENAME} in {base_dir} - run the venue's download script, or pass --venue and --year")

    pdfs = sorted(base_dir.rglob("*.pdf"))
    if args.limit:
        pdfs = pdfs[: args.limit]
    if not pdfs:
        sys.exit(f"No PDFs found under {base_dir}")

    total = len(pdfs)
    n_workers = max(1, min(args.workers, total))
    log(f"Uploading {total} PDFs from {base_dir} with {n_workers} threads (up_0 .. up_{n_workers - 1})\n")
    counts = {"ok": 0, "skipped": 0, "failed": 0}
    done = 0
    interrupted = False
    infos: dict = {}

    def process(pdf_path: Path, rel: str) -> str:
        info = infos[rel]
        info["worker"] = threading.current_thread().name
        start = time.monotonic()
        try:
            return upload_paper(
                thread_sb(), oa, pdf_path, base_dir,
                metadata.get(rel), args.venue, args.year, args.force,
            )
        finally:
            info["secs"] = time.monotonic() - start

    def account(fut) -> None:
        nonlocal done
        accounted.add(fut)
        rel = futures[fut]
        info = infos[rel]
        done += 1
        worker = info.get("worker", "up_?")
        secs = f" {info['secs']:.1f}s" if "secs" in info else ""
        color = _thread_color(worker, sys.stdout)
        reset = _RESET if color else ""
        red = _RED if sys.stderr.isatty() else ""
        red_reset = _RESET if red else ""
        try:
            status = fut.result()
        except Exception as e:
            counts["failed"] += 1
            log(
                f"{color}[{done}/{total}] [{worker}{secs}]{reset} "
                f"{red}ERROR {rel}: {e}{red_reset}",
                stream=sys.stderr,
            )
            if progress is not None:
                progress.advance("upload", info.get("secs", 0.0))
            return
        key = "ok" if status.startswith("ok") else ("skipped" if status.startswith("skipped") else "failed")
        counts[key] += 1
        if key == "failed":
            log(
                f"{color}[{done}/{total}] [{worker}{secs}]{reset} {red}{status}: {rel}{red_reset}",
                stream=sys.stderr,
            )
        else:
            log(f"{color}[{done}/{total}] [{worker}{secs}] {status}: {rel}{reset}")
        if progress is not None:
            progress.advance("skip" if key == "skipped" else "upload", info.get("secs", 0.0))

    pool = ThreadPoolExecutor(max_workers=n_workers, thread_name_prefix="up")
    futures = {}
    for pdf_path in pdfs:
        rel = str(pdf_path.relative_to(base_dir))
        infos[rel] = {}
        futures[pool.submit(process, pdf_path, rel)] = rel
    accounted: set = set()

    try:
        try:
            for fut in as_completed(futures):
                account(fut)
        except KeyboardInterrupt:
            interrupted = True
            cancelled = sum(1 for f in futures if f.cancel())
            remaining = [f for f in futures if not f.cancelled() and f not in accounted]
            log(
                f"\nInterrupted - cancelled {cancelled} queued uploads; "
                f"waiting for {len(remaining)} in flight (Ctrl-C again to abort now)...",
                stream=sys.stderr,
            )
            try:
                for fut in remaining:
                    account(fut)
            except KeyboardInterrupt:
                if progress is not None:
                    progress.close()
                print(
                    "\nAborted - any paper caught mid-upload is detected as "
                    "incomplete (row without chunks) and re-uploaded on the next run.",
                    file=sys.stderr,
                )
                pool.shutdown(wait=False, cancel_futures=True)
                os._exit(130)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    status_word = "Interrupted" if interrupted else "Done"
    tail = f" not-attempted={total - done}" if interrupted else ""
    log(f"\n{status_word}. uploaded={counts['ok']} skipped={counts['skipped']} failed={counts['failed']}{tail}")
    if interrupted:
        if progress is not None:
            progress.close()
        print("Re-run the same command to resume where it left off.")
        sys.exit(130)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory",
        nargs="?",
        help="Venue data directory (e.g. Database/rss/rss2025/data), venue name "
        "(e.g. rss2025, nvidia), or 'all' to upload every venue with pending "
        "papers. Omit to list available venues.",
    )
    parser.add_argument("--venue", help="Fallback venue label when papers.json is missing, e.g. 'RSS 2026'")
    parser.add_argument("--year", type=int, help="Fallback year when papers.json is missing")
    parser.add_argument("--limit", type=int, help="Only upload the first N PDFs per venue (smoke test)")
    parser.add_argument("--force", action="store_true", help="Re-upload papers already in the DB")
    parser.add_argument(
        "--workers", type=int, default=UPLOAD_WORKERS,
        help=f"Concurrent uploads (default {UPLOAD_WORKERS}); use 1 for serial behavior",
    )
    args = parser.parse_args()

    if args.directory is None:
        print_venue_listing()
        return

    load_dotenv(ROOT / ".env")
    for var in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "OPENAI_API_KEY"):
        if not os.environ.get(var):
            sys.exit(f"{var} is not set in .env")

    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    oa = OpenAI()  # thread-safe; shared across workers
    ensure_bucket(sb)

    # The supabase client multiplexes one HTTP/2 connection whose protocol
    # state is NOT safe under concurrent threads (ConnectionTerminated /
    # EAGAIN storms) - give each worker thread its own client instead.
    tls = threading.local()

    def thread_sb() -> Client:
        if not hasattr(tls, "sb"):
            tls.sb = create_client(
                os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"]
            )
        return tls.sb

    if args.directory == "all":
        # Plan first so the overall progress bar knows this run's true total,
        # and how much of it is fast skips vs real uploads (for the ETA).
        plan: list[tuple[Path, int]] = []
        expected_uploads = 0
        for d in discover_data_dirs():
            paths = sorted(str(p.relative_to(d)) for p in d.rglob("*.pdf"))
            if not paths:
                continue
            if not (d / METADATA_FILENAME).exists():
                print(f"{d.parent.name}: no {METADATA_FILENAME}, skipping")
                continue
            uploaded_here = None
            if not args.force:
                # Fast path: skip the per-paper scan when everything local is up.
                try:
                    uploaded_here = count_uploaded(sb, paths)
                    if uploaded_here == len(paths):
                        print(f"{d.parent.name}: complete ({len(paths)}/{len(paths)} local PDFs uploaded)")
                        continue
                except Exception:
                    uploaded_here = None  # fall through to the per-paper scan
            n = min(len(paths), args.limit) if args.limit else len(paths)
            plan.append((d, n))
            skips_est = 0 if (args.force or uploaded_here is None) else min(uploaded_here, n)
            expected_uploads += n - skips_est

        if not plan:
            print("\nNothing pending - every venue with local PDFs is fully uploaded.")
            return

        progress = ProgressBar(sum(n for _, n in plan), expected_uploads=expected_uploads)
        totals = {"ok": 0, "skipped": 0, "failed": 0}
        for d, _ in plan:
            progress.log(f"\n=== {d.parent.name} ===")
            counts = upload_venue(oa, d, args, thread_sb, progress=progress)
            for key in totals:
                totals[key] += counts[key]
        progress.close()
        print(f"\nAll venues done. uploaded={totals['ok']} skipped={totals['skipped']} failed={totals['failed']}")
        return

    base_dir = resolve_directory(args.directory)
    upload_venue(oa, base_dir, args, thread_sb)


if __name__ == "__main__":
    main()
