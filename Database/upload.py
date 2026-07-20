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
import time
from pathlib import Path

import fitz  # PyMuPDF
import tiktoken
from dotenv import load_dotenv
from openai import OpenAI
from supabase import Client, create_client

ROOT = Path(__file__).resolve().parent.parent
METADATA_FILENAME = "papers.json"

EMBED_MODEL = "text-embedding-3-small"
EMBED_DIMS = 1024
CHUNK_TOKENS = 800
CHUNK_OVERLAP_TOKENS = 150
EMBED_BATCH_SIZE = 100
ABSTRACT_MAX_CHARS = 2500
STORAGE_BUCKET = "paper-pdfs"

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

    # Duplicate detection: same content (hash) or same relative path.
    by_hash = (
        sb.table("papers").select("id").eq("file_sha256", file_sha256).execute().data
    )
    by_path = (
        sb.table("papers").select("id").eq("source_path", source_path).execute().data
    )
    existing_ids = {row["id"] for row in by_hash + by_path}
    if existing_ids and not force:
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
            if updates:
                for paper_id in existing_ids:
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
        pdf_storage_path = upload_pdf(sb, pdf_bytes, source_path)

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
        for i in range(0, len(rows), 200):
            sb.table("chunks").insert(rows[i : i + 200]).execute()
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

    return f"ok ({len(chunks)} chunks, {num_pages} pages, category={category})"


def discover_data_dirs() -> list[Path]:
    """All venue data directories (Database/<venue>/data, Database/<family>/<venue>/data)."""
    db_dir = Path(__file__).resolve().parent
    dirs = list(db_dir.glob("*/data")) + list(db_dir.glob("*/*/data"))
    return sorted(d for d in dirs if d.is_dir())


def resolve_directory(arg: str | None) -> Path:
    """Turn the CLI argument into a data directory, regardless of the CWD.

    Accepts a bare venue name like "rss2026"/"nvidia", or a path (the data dir
    itself or its venue folder) relative to the CWD, the repo root, or
    Database/. With no argument, lists what's available.
    """
    db_dir = Path(__file__).resolve().parent
    if arg is None:
        script = sys.argv[0] or "Database/upload.py"
        lines = ["Specify which venue to upload. Available venues:"]
        for d in discover_data_dirs():
            n_pdfs = sum(1 for _ in d.rglob("*.pdf"))
            meta = "" if (d / METADATA_FILENAME).exists() else ", no papers.json"
            lines.append(f"  python {script} {d.parent.name}  ({n_pdfs} PDFs{meta})")
        sys.exit("\n".join(lines))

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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory",
        nargs="?",
        help="Venue data directory (e.g. Database/rss/rss2025/data) or venue name "
        "(e.g. rss2025, nvidia). Omit to list available venues.",
    )
    parser.add_argument("--venue", help="Fallback venue label when papers.json is missing, e.g. 'RSS 2026'")
    parser.add_argument("--year", type=int, help="Fallback year when papers.json is missing")
    parser.add_argument("--limit", type=int, help="Only upload the first N PDFs (smoke test)")
    parser.add_argument("--force", action="store_true", help="Re-upload papers already in the DB")
    args = parser.parse_args()

    base_dir = resolve_directory(args.directory)

    load_dotenv(ROOT / ".env")
    for var in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "OPENAI_API_KEY"):
        if not os.environ.get(var):
            sys.exit(f"{var} is not set in .env")

    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    oa = OpenAI()
    ensure_bucket(sb)

    metadata = load_metadata(base_dir)
    if metadata:
        print(f"Loaded {METADATA_FILENAME} with {len(metadata)} entries")
    elif not (args.venue and args.year):
        sys.exit(f"No {METADATA_FILENAME} in {base_dir} - run the venue's download script, or pass --venue and --year")

    pdfs = sorted(base_dir.rglob("*.pdf"))
    if args.limit:
        pdfs = pdfs[: args.limit]
    if not pdfs:
        sys.exit(f"No PDFs found under {base_dir}")

    print(f"Uploading {len(pdfs)} PDFs from {base_dir}\n")
    counts = {"ok": 0, "skipped": 0, "failed": 0}
    for n, pdf_path in enumerate(pdfs, 1):
        rel = pdf_path.relative_to(base_dir)
        try:
            status = upload_paper(
                sb, oa, pdf_path, base_dir,
                metadata.get(str(rel)), args.venue, args.year, args.force,
            )
        except Exception as e:
            print(f"[{n}/{len(pdfs)}] ERROR {rel}: {e}")
            counts["failed"] += 1
            continue
        key = "ok" if status.startswith("ok") else ("skipped" if status.startswith("skipped") else "failed")
        counts[key] += 1
        print(f"[{n}/{len(pdfs)}] {status}: {rel}")

    print(f"\nDone. uploaded={counts['ok']} skipped={counts['skipped']} failed={counts['failed']}")


if __name__ == "__main__":
    main()
