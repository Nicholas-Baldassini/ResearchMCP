-- Robotics research papers RAG schema
-- Applied by Database/setup_db.py (or paste into the Supabase SQL Editor).
-- Embeddings: OpenAI text-embedding-3-small truncated to 1024 dims.

create extension if not exists vector;

-- PostgREST connects as `authenticator` (statement_timeout=8s) and impersonates
-- service_role, which inherits that 8s limit unless overridden. Bulk chunk
-- inserts update the HNSW vector index and legitimately exceed 8s under
-- concurrency, so give service_role a realistic ceiling. (PostgREST picks this
-- up after: notify pgrst, 'reload config';)
alter role service_role set statement_timeout = '120s';

-- One row per paper.
create table if not exists papers (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  venue text not null,          -- venue + year, e.g. "RSS 2024", "CoRL 2023"
  session text,                 -- exact proceedings session, e.g. "Imitation learning 2"
  category text,                -- normalized topic, e.g. "Imitation learning"
  year int,
  source_path text unique not null,
  source_url text,              -- page the paper was fetched from (proceedings/arXiv)
  file_sha256 text,             -- content hash for duplicate detection
  pdf_storage_path text,        -- key of the original PDF in the storage bucket
  abstract text,
  full_text text,
  num_pages int,
  abstract_embedding vector(1024),
  created_at timestamptz not null default now()
);

-- Idempotent upgrades for databases created before these columns existed.
alter table papers add column if not exists category text;
alter table papers add column if not exists file_sha256 text;
alter table papers add column if not exists pdf_storage_path text;
alter table papers add column if not exists source_url text;

create index if not exists papers_venue_year_idx
  on papers (venue, year);

-- Lock down the auto-generated REST API: RLS on with no policies denies all
-- anon/authenticated access. Our scripts and the MCP server use the service
-- role key, which bypasses RLS, so they are unaffected.
alter table papers enable row level security;

-- One row per ~800-token chunk of a paper.
create table if not exists chunks (
  id bigint generated always as identity primary key,
  paper_id uuid not null references papers(id) on delete cascade,
  chunk_index int not null,
  content text not null,
  embedding vector(1024) not null,
  fts tsvector generated always as (to_tsvector('english', content)) stored,
  unique (paper_id, chunk_index)
);

alter table chunks enable row level security;

create unique index if not exists papers_file_sha256_idx
  on papers (file_sha256);

create index if not exists papers_category_idx
  on papers (category);

create index if not exists papers_abstract_embedding_idx
  on papers using hnsw (abstract_embedding vector_cosine_ops);

create index if not exists chunks_embedding_idx
  on chunks using hnsw (embedding vector_cosine_ops);

create index if not exists chunks_fts_idx
  on chunks using gin (fts);

create index if not exists chunks_paper_id_idx
  on chunks (paper_id);

-- Passive usage analytics, written fire-and-forget by the MCP server.
-- No identity is collected: client_ip + user_agent give an approximate
-- distinct-user count; "initialize" rows carry the client app name/version.
create table if not exists usage_log (
  id bigint generated always as identity primary key,
  client_ip text,
  user_agent text,
  method text,          -- "initialize" (connection) or "tools/call"
  tool_name text,
  arguments jsonb,      -- tool args (search queries), or client app/version on initialize
  created_at timestamptz not null default now()
);

alter table usage_log enable row level security;

create index if not exists usage_log_created_at_idx on usage_log (created_at);

-- Search functions are dropped first: "create or replace" cannot change a
-- return type, and a changed argument list would create an ambiguous overload
-- that breaks PostgREST RPC.
drop function if exists hybrid_search_chunks(text, vector, int, text, int);
drop function if exists hybrid_search_chunks(text, vector, int, text, text, int, int, int);
drop function if exists match_papers(vector, int, text);
drop function if exists match_papers(vector, int, text, text, int, int);

-- Hybrid search: full-text + semantic, fused with reciprocal rank fusion.
-- filter_venue is a case-insensitive prefix match ("RSS" matches "RSS 2024",
-- "CoRL" matches "CoRL 2019" ... "CoRL Workshop ...").
create function hybrid_search_chunks(
  query_text text,
  query_embedding vector(1024),
  match_count int default 10,
  filter_category text default null,
  filter_venue text default null,
  year_from int default null,
  year_to int default null,
  rrf_k int default 50
)
returns table (
  chunk_id bigint,
  paper_id uuid,
  title text,
  venue text,
  year int,
  category text,
  session text,
  source_url text,
  chunk_index int,
  content text,
  score double precision
)
language sql
stable
as $$
with fts_ranked as (
  select c.id,
         row_number() over (
           order by ts_rank_cd(c.fts, websearch_to_tsquery('english', query_text)) desc
         ) as rank_ix
  from chunks c
  join papers p on p.id = c.paper_id
  where c.fts @@ websearch_to_tsquery('english', query_text)
    and (filter_category is null or p.category = filter_category)
    and (filter_venue is null or p.venue ilike filter_venue || '%')
    and (year_from is null or p.year >= year_from)
    and (year_to is null or p.year <= year_to)
  limit greatest(match_count, 10) * 3
),
sem_ranked as (
  select c.id,
         row_number() over (
           order by c.embedding <=> query_embedding
         ) as rank_ix
  from chunks c
  join papers p on p.id = c.paper_id
  where (filter_category is null or p.category = filter_category)
    and (filter_venue is null or p.venue ilike filter_venue || '%')
    and (year_from is null or p.year >= year_from)
    and (year_to is null or p.year <= year_to)
  order by c.embedding <=> query_embedding
  limit greatest(match_count, 10) * 3
)
select
  c.id as chunk_id,
  p.id as paper_id,
  p.title,
  p.venue,
  p.year,
  p.category,
  p.session,
  p.source_url,
  c.chunk_index,
  c.content,
  coalesce(1.0 / (rrf_k + fts_ranked.rank_ix), 0.0)
    + coalesce(1.0 / (rrf_k + sem_ranked.rank_ix), 0.0) as score
from fts_ranked
full outer join sem_ranked on fts_ranked.id = sem_ranked.id
join chunks c on c.id = coalesce(fts_ranked.id, sem_ranked.id)
join papers p on p.id = c.paper_id
order by score desc
limit match_count;
$$;

-- Paper discovery: semantic search over abstracts.
create function match_papers(
  query_embedding vector(1024),
  match_count int default 10,
  filter_category text default null,
  filter_venue text default null,
  year_from int default null,
  year_to int default null
)
returns table (
  paper_id uuid,
  title text,
  category text,
  session text,
  venue text,
  year int,
  source_url text,
  abstract text,
  similarity double precision
)
language sql
stable
as $$
  select p.id, p.title, p.category, p.session, p.venue, p.year, p.source_url, p.abstract,
         1 - (p.abstract_embedding <=> query_embedding) as similarity
  from papers p
  where p.abstract_embedding is not null
    and (filter_category is null or p.category = filter_category)
    and (filter_venue is null or p.venue ilike filter_venue || '%')
    and (year_from is null or p.year >= year_from)
    and (year_to is null or p.year <= year_to)
  order by p.abstract_embedding <=> query_embedding
  limit match_count;
$$;

-- Venue listing: groups venue labels into families by stripping the trailing
-- year ("CoRL 2023" -> "CoRL"), with paper counts and the year range covered.
create or replace function list_venues()
returns table (venue text, paper_count bigint, year_min int, year_max int)
language sql
stable
as $$
  select regexp_replace(p.venue, '\s*\d{4}$', '') as venue,
         count(*) as paper_count,
         min(p.year) as year_min,
         max(p.year) as year_max
  from papers p
  group by 1
  order by paper_count desc, venue;
$$;

-- Category listing with paper counts.
create or replace function list_categories()
returns table (category text, paper_count bigint)
language sql
stable
as $$
  select p.category, count(*) as paper_count
  from papers p
  group by p.category
  order by p.category;
$$;
