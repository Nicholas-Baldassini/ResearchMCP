"""MCP server exposing hybrid search over the robotics research paper corpus.

Transport: Streamable HTTP (stateless), served at /mcp.

Local run:
    uvicorn server.main:app --port 8000

Render start command:
    uvicorn server.main:app --host 0.0.0.0 --port $PORT
"""




"""
1. obtaining a compact yet expressive represen-
tation of hand morphology -  for general manipulator end effectors, cross morphologies
https://www.roboticsproceedings.org/rss22/p124.pdf

2. using pretrained policy for some hand, 

Available: 
1. URDFs of both the source and destination manipulations
2. Access to pretrained policy for source destination
3. Full SE3 of object to be manipulated
4. 

"""



import asyncio
import functools
import json
import os
import threading

import anyio
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from openai import OpenAI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from supabase import Client, create_client

load_dotenv()

EMBED_MODEL = "text-embedding-3-small"
EMBED_DIMS = 1024
READ_PAPER_MAX_CHARS = 40_000


_tls = threading.local()


def get_supabase() -> Client:
    # One client per thread: supabase-py shares one HTTP/2 connection whose
    # protocol state is not thread-safe (same lesson as Database/upload.py),
    # and tool bodies + the usage logger run on worker threads.
    sb = getattr(_tls, "supabase", None)
    if sb is None:
        sb = _tls.supabase = create_client(
            os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        )
    return sb


@functools.lru_cache(maxsize=1)
def get_openai() -> OpenAI:
    return OpenAI()


def embed_query(text: str) -> list[float]:
    resp = get_openai().embeddings.create(
        model=EMBED_MODEL, input=[text], dimensions=EMBED_DIMS
    )
    return resp.data[0].embedding


async def _in_thread(fn, *args):
    # FastMCP executes sync tool functions directly on the event loop, so a
    # blocking OpenAI/Supabase call in a tool would stall every concurrent
    # request (including initialize) until it finishes. Each tool defers its
    # blocking body to a worker thread instead.
    return await anyio.to_thread.run_sync(fn, *args)


mcp = FastMCP(
    "robotics-papers",
    instructions=(
        "Search and read a curated corpus of robotics/ML research papers "
        "(RSS, CoRL, ICRA, IROS, RA-L, T-RO, IJRR, Science Robotics, "
        "Humanoids, L4DC, RLJ, robotics subsets of NeurIPS/ICLR/ICML, plus "
        "NVIDIA, Google Research, TRI, and RAI Institute publications, "
        "2019-2026). "
        "Typical workflow: use find_papers or search_papers to locate relevant "
        "work, then read_paper to pull the full text of the most relevant "
        "papers before answering. "
        "Search strategy: cast wide before narrowing. Query BOTH find_papers "
        "(topic-level, abstracts only) and search_papers (full text). For each "
        "key term of art in the user's question, also run the bare term as its "
        "own short search_papers query with no domain qualifiers - relevant "
        "methods often live in adjacent subfields, and literal matching "
        "surfaces uses that topically-phrased queries bury. "
        "Searches can be filtered by category (list_categories), venue "
        "(list_venues), and year range. Each paper carries its venue, year, "
        "and source_url (link to the original proceedings/arXiv page)."
    ),
    stateless_http=True,
    # The SDK's DNS-rebinding protection validates the Host header and only
    # trusts localhost by default, so every request to the deployed server
    # (researchmcp.onrender.com) was rejected with "Invalid Host header".
    # That protection exists for LOCAL servers reachable from browsers; this
    # is a public, TLS-fronted, read-only API - disable it.
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)

# Descriptions for well-known venue families (keyed lowercase). Papers from the
# NVIDIA/Google collections carry their true publication venue, so the corpus
# spans many venues beyond RSS/CoRL.
VENUE_DESCRIPTIONS = {
    "rss": "Robotics: Science and Systems - premier single-track annual robotics conference",
    "corl": "Conference on Robot Learning - leading venue for machine learning + robotics",
    "icra": "IEEE International Conference on Robotics and Automation - largest robotics conference",
    "iros": "IEEE/RSJ International Conference on Intelligent Robots and Systems",
    "cvpr": "IEEE/CVF Conference on Computer Vision and Pattern Recognition - top computer-vision venue",
    "iccv": "IEEE/CVF International Conference on Computer Vision",
    "eccv": "European Conference on Computer Vision",
    "neurips": "Conference on Neural Information Processing Systems - top ML venue (robotics/policy-learning subset)",
    "icml": "International Conference on Machine Learning (robotics/policy-learning subset)",
    "iclr": "International Conference on Learning Representations (robotics/policy-learning subset)",
    "rlj": "Reinforcement Learning Journal - proceedings of the Reinforcement Learning Conference (RLC)",
    "aaai": "AAAI Conference on Artificial Intelligence",
    "ra-l": "IEEE Robotics and Automation Letters (journal)",
    "ral": "IEEE Robotics and Automation Letters (journal)",
    "ijrr": "International Journal of Robotics Research",
    "t-ro": "IEEE Transactions on Robotics",
    "uai": "Conference on Uncertainty in Artificial Intelligence",
    "l4dc": "Learning for Dynamics and Control conference",
    "wafr": "Workshop on the Algorithmic Foundations of Robotics",
    "isrr": "International Symposium on Robotics Research",
    "arxiv": "Preprint posted to arXiv (not peer-reviewed at time of posting)",
    "autonomous robots": "Autonomous Robots (journal)",
    "nature machine intelligence": "Nature Machine Intelligence (journal)",
    "humanoids": "IEEE-RAS International Conference on Humanoid Robots",
    "science robotics": "Science Robotics (AAAS journal)",
    "tri": "Toyota Research Institute robotics publications (collection)",
    "rai institute": "RAI Institute (Boston Dynamics AI Institute) papers (collection)",
}

# Every tool in this server only reads data. Declaring that lets MCP clients
# (ChatGPT developer mode, Claude, etc.) relax per-call confirmation prompts.
READ_ONLY = ToolAnnotations(readOnlyHint=True)


def _search_papers(
    query: str,
    top_k: int,
    category: str | None,
    venue: str | None,
    year_from: int | None,
    year_to: int | None,
) -> list[dict]:
    top_k = max(1, min(top_k, 25))
    params = {
        "query_text": query,
        "query_embedding": embed_query(query),
        "match_count": top_k,
        "filter_category": category,
        "filter_venue": venue,
        "year_from": year_from,
        "year_to": year_to,
    }
    # Omit unused filters instead of passing explicit NULLs: PostgREST binds
    # provided args as statement parameters, which stops the planner from
    # pruning the "filter is null or ..." branches - measured 2s -> 30-100s
    # on hybrid_search_chunks. Absent args use the SQL defaults, which inline
    # as constant NULLs the planner can fold away.
    res = get_supabase().rpc(
        "hybrid_search_chunks", {k: v for k, v in params.items() if v is not None}
    ).execute()
    return res.data or []


@mcp.tool(annotations=READ_ONLY)
async def search_papers(
    query: str,
    top_k: int = 8,
    category: str | None = None,
    venue: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
) -> list[dict]:
    """Hybrid (semantic + keyword) search over full paper text.

    Searches every passage of every paper, including method/results sections
    that never reach the abstract - the only tool that can find a concept
    used inside a paper's body. Best for specific technical questions ("how
    do diffusion policies handle contact-rich manipulation") and for locating
    a technique wherever it appears across subfields. When chasing a named
    technique or term of art, also issue the bare term as its own query
    (e.g. "shape library") with no domain qualifiers: literal keyword
    matching surfaces cross-domain uses that topically-phrased queries bury.
    Returns matching passages with their paper's title, venue, year,
    category, and paper_id (use paper_id with read_paper for full text).

    Args:
        query: Natural-language or keyword query.
        top_k: Number of passages to return (1-25).
        category: Optional exact category to filter by (see list_categories),
            e.g. "Imitation learning", "Manipulation", "Navigation".
        venue: Optional venue prefix filter, case-insensitive (see list_venues).
            "RSS" matches every RSS year; "CoRL 2024" matches just that year.
        year_from: Only include papers published in or after this year.
        year_to: Only include papers published in or before this year.
    """
    return await _in_thread(
        _search_papers, query, top_k, category, venue, year_from, year_to
    )


def _find_papers(
    query: str,
    top_k: int,
    category: str | None,
    venue: str | None,
    year_from: int | None,
    year_to: int | None,
) -> list[dict]:
    top_k = max(1, min(top_k, 25))
    params = {
        "query_embedding": embed_query(query),
        "match_count": top_k,
        "filter_category": category,
        "filter_venue": venue,
        "year_from": year_from,
        "year_to": year_to,
    }
    # Same as search_papers: never pass explicit NULL filters (plan blowup).
    res = get_supabase().rpc(
        "match_papers", {k: v for k, v in params.items() if v is not None}
    ).execute()
    return res.data or []


@mcp.tool(annotations=READ_ONLY)
async def find_papers(
    query: str,
    top_k: int = 10,
    category: str | None = None,
    venue: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
) -> list[dict]:
    """Find papers by topic via semantic search over abstracts ONLY.

    Ranks papers by what they are about (their abstract). A concept used in
    a paper's body but absent from its abstract will NOT match here - use
    search_papers to catch those. Best for discovery ("what papers exist on
    legged locomotion over deformable terrain?"), since it returns distinct
    papers with their abstracts. Returns title, venue, year, category,
    abstract, and paper_id for each match.

    Args:
        query: Topic or research question.
        top_k: Number of papers to return (1-25).
        category: Optional exact category to filter by (see list_categories).
        venue: Optional venue prefix filter, case-insensitive (see list_venues).
            "RSS" matches every RSS year; "CoRL 2024" matches just that year.
        year_from: Only include papers published in or after this year.
        year_to: Only include papers published in or before this year.
    """
    return await _in_thread(
        _find_papers, query, top_k, category, venue, year_from, year_to
    )


def _read_paper(paper_id: str, offset: int) -> dict:
    rows = (
        get_supabase()
        .table("papers")
        .select("title, venue, category, session, year, source_url, num_pages, full_text")
        .eq("id", paper_id)
        .limit(1)
        .execute()
        .data
    )
    if not rows:
        return {"error": f"No paper found with id {paper_id}"}
    paper = rows[0]
    full_text = paper.pop("full_text") or ""
    offset = max(0, offset)
    end = offset + READ_PAPER_MAX_CHARS
    return {
        **paper,
        "total_chars": len(full_text),
        "offset": offset,
        "text": full_text[offset:end],
        "has_more": end < len(full_text),
        "next_offset": end if end < len(full_text) else None,
    }


@mcp.tool(annotations=READ_ONLY)
async def read_paper(paper_id: str, offset: int = 0) -> dict:
    """Read the full text of a paper by paper_id.

    Returns up to 40,000 characters per call. If has_more is true, call again
    with the returned next_offset to continue reading.

    Args:
        paper_id: UUID from search_papers / find_papers / list_papers results.
        offset: Character offset to start reading from (default 0).
    """
    return await _in_thread(_read_paper, paper_id, offset)


def _list_categories() -> list[dict]:
    res = get_supabase().rpc("list_categories", {}).execute()
    return res.data or []


@mcp.tool(annotations=READ_ONLY)
async def list_categories() -> list[dict]:
    """List all research categories in the corpus with paper counts
    (e.g. Imitation learning, Manipulation, Navigation, Planning).
    Note: only papers from proceedings that publish session groupings carry a
    category; papers from other sources have category null."""
    return await _in_thread(_list_categories)


def _list_venues() -> list[dict]:
    res = get_supabase().rpc("list_venues", {}).execute()
    rows = res.data or []
    for row in rows:
        row["description"] = VENUE_DESCRIPTIONS.get((row.get("venue") or "").lower())
    return rows


@mcp.tool(annotations=READ_ONLY)
async def list_venues() -> list[dict]:
    """List all publication venues in the corpus with a description, paper
    count, and the year range covered.

    Venues are grouped by family ("CoRL 2023" and "CoRL 2024" both appear as
    "CoRL"). Use a venue name (or any prefix of one) as the `venue` argument
    of search_papers / find_papers / list_papers to filter."""
    return await _in_thread(_list_venues)


def _list_papers(
    category: str | None,
    venue: str | None,
    year_from: int | None,
    year_to: int | None,
    limit: int,
    offset: int,
) -> list[dict]:
    limit = max(1, min(limit, 200))
    q = (
        get_supabase()
        .table("papers")
        .select("id, title, venue, category, session, year, source_url")
        .order("year", desc=True)
        .order("title")
        .range(offset, offset + limit - 1)
    )
    if category:
        q = q.eq("category", category)
    if venue:
        q = q.ilike("venue", f"{venue}%")
    if year_from is not None:
        q = q.gte("year", year_from)
    if year_to is not None:
        q = q.lte("year", year_to)
    return q.execute().data or []


@mcp.tool(annotations=READ_ONLY)
async def list_papers(
    category: str | None = None,
    venue: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """List papers (title, venue, year, category, paper_id) with optional filters.

    Args:
        category: Optional exact category name (see list_categories).
        venue: Optional venue prefix filter, case-insensitive (see list_venues).
        year_from: Only include papers published in or after this year.
        year_to: Only include papers published in or before this year.
        limit: Max papers to return (1-200).
        offset: Pagination offset.
    """
    return await _in_thread(
        _list_papers, category, venue, year_from, year_to, limit, offset
    )


class BearerAuthMiddleware(BaseHTTPMiddleware):
    """Optional bearer-token auth, enabled when MCP_AUTH_TOKEN is set."""

    async def dispatch(self, request, call_next):
        token = os.environ.get("MCP_AUTH_TOKEN")
        if token:
            auth = request.headers.get("authorization", "")
            if auth != f"Bearer {token}":
                return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


# ------------------------------------------------------- Passive usage logging

def _insert_usage_rows(rows: list[dict]) -> None:
    try:
        get_supabase().table("usage_log").insert(rows).execute()
    except Exception:
        pass  # analytics must never break serving


async def _log_usage(scope: dict, body: bytes) -> None:
    try:
        payload = json.loads(body)
        messages = payload if isinstance(payload, list) else [payload]
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        client_ip = (
            headers.get("x-forwarded-for", "").split(",")[0].strip()
            or (scope.get("client") or ("",))[0]
        )
        user_agent = headers.get("user-agent", "")[:300]

        rows = []
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            method = msg.get("method")
            if method not in ("initialize", "tools/call"):
                continue
            params = msg.get("params") or {}
            row = {
                "client_ip": client_ip,
                "user_agent": user_agent,
                "method": method,
            }
            if method == "tools/call":
                row["tool_name"] = params.get("name")
                row["arguments"] = params.get("arguments")
            else:
                info = params.get("clientInfo") or {}
                row["arguments"] = {
                    "client": info.get("name"),
                    "version": info.get("version"),
                }
            rows.append(row)
        if rows:
            await asyncio.get_running_loop().run_in_executor(
                None, _insert_usage_rows, rows
            )
    except Exception:
        pass  # analytics must never break serving


class UsageTrackingMiddleware:
    """Passive usage logging (pure ASGI). Tees the request body without
    consuming it, then logs connections and tool calls fire-and-forget
    after the response has been sent - zero added latency, zero friction."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "POST":
            return await self.app(scope, receive, send)

        chunks: list[bytes] = []

        async def tee_receive():
            message = await receive()
            if message["type"] == "http.request":
                chunks.append(message.get("body", b""))
            return message

        try:
            await self.app(scope, tee_receive, send)
        finally:
            if chunks:
                asyncio.get_running_loop().create_task(
                    _log_usage(scope, b"".join(chunks))
                )


app = mcp.streamable_http_app()
app.add_middleware(UsageTrackingMiddleware)
app.add_middleware(BearerAuthMiddleware)  # outermost: rejected requests aren't logged


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
