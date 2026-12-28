-- =============================================================================
-- ResearchPilot AI — Initial Supabase PostgreSQL + pgvector Schema Migration
-- Includes RLS policies, indexes, Storage bucket hint, and hybrid search RPCs.
-- =============================================================================

create extension if not exists pgcrypto;
create extension if not exists vector;

-- -----------------------------------------------------------------------------
-- 1. profiles (user display preferences; isolated from document metadata)
-- -----------------------------------------------------------------------------
create table if not exists public.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    display_name text,
    avatar_url text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

drop policy if exists "Users can view own profile" on public.profiles;
create policy "Users can view own profile"
    on public.profiles for select
    using (auth.uid() = id);

drop policy if exists "Users can insert own profile" on public.profiles;
create policy "Users can insert own profile"
    on public.profiles for insert
    with check (auth.uid() = id);

drop policy if exists "Users can update own profile" on public.profiles;
create policy "Users can update own profile"
    on public.profiles for update
    using (auth.uid() = id)
    with check (auth.uid() = id);

-- Auto-create profile row on new Supabase Auth user signup (safe with Google OAuth)
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
declare
    inferred_name text;
begin
    inferred_name := nullif(trim(coalesce(
        new.raw_user_meta_data ->> 'full_name',
        new.raw_user_meta_data ->> 'name',
        ''
    )), '');
    insert into public.profiles (id, display_name, avatar_url)
    values (
        new.id,
        inferred_name,
        nullif(trim(coalesce(new.raw_user_meta_data ->> 'avatar_url', '')), '')
    )
    on conflict (id) do nothing;
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- -----------------------------------------------------------------------------
-- 2. research_sessions
-- -----------------------------------------------------------------------------
create table if not exists public.research_sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    title text not null,
    research_mode text not null check (research_mode in ('web', 'document', 'combined')),
    status text not null default 'created' check (status in ('created', 'running', 'completed', 'failed')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists idx_research_sessions_user_updated
    on public.research_sessions (user_id, updated_at desc);

alter table public.research_sessions enable row level security;

drop policy if exists "Users manage own research sessions" on public.research_sessions;
create policy "Users manage own research sessions"
    on public.research_sessions for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- -----------------------------------------------------------------------------
-- 3. documents
-- -----------------------------------------------------------------------------
create table if not exists public.documents (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    original_filename text not null,
    storage_path text not null,
    mime_type text,
    content_hash text not null,
    processing_status text not null default 'processing'
        check (processing_status in ('processing', 'ready', 'failed')),
    error_message text,
    file_size bigint not null check (file_size >= 0),
    page_count integer,
    chunk_count integer not null default 0,
    embedding_model text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint uq_documents_user_hash unique (user_id, content_hash)
);

create index if not exists idx_documents_user_created
    on public.documents (user_id, created_at desc);

alter table public.documents enable row level security;

drop policy if exists "Users manage own documents" on public.documents;
create policy "Users manage own documents"
    on public.documents for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- -----------------------------------------------------------------------------
-- 4. document_chunks (pgvector + PostgreSQL full-text search)
-- -----------------------------------------------------------------------------
create table if not exists public.document_chunks (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    document_id uuid not null references public.documents (id) on delete cascade,
    chunk_index integer not null check (chunk_index >= 0),
    chunk_text text not null,
    page_number integer,
    embedding vector(768) not null,
    embedding_model text not null,
    metadata jsonb not null default '{}'::jsonb,
    fts tsvector generated always as (to_tsvector('english', coalesce(chunk_text, ''))) stored,
    created_at timestamptz not null default now()
);

create index if not exists idx_document_chunks_user_doc
    on public.document_chunks (user_id, document_id);

create index if not exists idx_document_chunks_fts
    on public.document_chunks using gin (fts);

create index if not exists idx_document_chunks_embedding_hnsw
    on public.document_chunks using hnsw (embedding vector_cosine_ops);

alter table public.document_chunks enable row level security;

drop policy if exists "Users manage own document chunks" on public.document_chunks;
create policy "Users manage own document chunks"
    on public.document_chunks for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- -----------------------------------------------------------------------------
-- 5. research_reports
-- -----------------------------------------------------------------------------
create table if not exists public.research_reports (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null references public.research_sessions (id) on delete cascade,
    user_id uuid not null references auth.users (id) on delete cascade,
    report_content jsonb not null,
    sources jsonb not null default '[]'::jsonb,
    quality_metrics jsonb,
    created_at timestamptz not null default now()
);

create index if not exists idx_research_reports_user_session
    on public.research_reports (user_id, session_id, created_at desc);

alter table public.research_reports enable row level security;

drop policy if exists "Users manage own research reports" on public.research_reports;
create policy "Users manage own research reports"
    on public.research_reports for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- -----------------------------------------------------------------------------
-- 6. research_messages (conversation context & follow-up Q&A)
-- -----------------------------------------------------------------------------
create table if not exists public.research_messages (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null references public.research_sessions (id) on delete cascade,
    user_id uuid not null references auth.users (id) on delete cascade,
    role text not null check (role in ('user', 'assistant', 'system')),
    content text not null,
    created_at timestamptz not null default now()
);

create index if not exists idx_research_messages_session_created
    on public.research_messages (session_id, created_at asc);

alter table public.research_messages enable row level security;

drop policy if exists "Users manage own research messages" on public.research_messages;
create policy "Users manage own research messages"
    on public.research_messages for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- -----------------------------------------------------------------------------
-- 7. usage_tracking (server-side daily quota enforcement)
-- -----------------------------------------------------------------------------
create table if not exists public.usage_tracking (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    usage_date date not null default current_date,
    research_requests integer not null default 0 check (research_requests >= 0),
    embedding_usage integer not null default 0 check (embedding_usage >= 0),
    updated_at timestamptz not null default now(),
    constraint uq_usage_user_date unique (user_id, usage_date)
);

alter table public.usage_tracking enable row level security;

drop policy if exists "Users can view own usage" on public.usage_tracking;
create policy "Users can view own usage"
    on public.usage_tracking for select
    using (auth.uid() = user_id);

-- -----------------------------------------------------------------------------
-- 8. Updated-at helper trigger
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists trg_profiles_updated_at on public.profiles;
create trigger trg_profiles_updated_at before update on public.profiles
    for each row execute function public.set_updated_at();

drop trigger if exists trg_sessions_updated_at on public.research_sessions;
create trigger trg_sessions_updated_at before update on public.research_sessions
    for each row execute function public.set_updated_at();

drop trigger if exists trg_documents_updated_at on public.documents;
create trigger trg_documents_updated_at before update on public.documents
    for each row execute function public.set_updated_at();

drop trigger if exists trg_usage_updated_at on public.usage_tracking;
create trigger trg_usage_updated_at before update on public.usage_tracking
    for each row execute function public.set_updated_at();

-- -----------------------------------------------------------------------------
-- 9. Hybrid Retrieval RPCs (strictly scoped by user_id and document_ids)
-- -----------------------------------------------------------------------------
create or replace function public.match_document_chunks(
    query_embedding vector(768),
    match_user_id uuid,
    match_document_ids uuid[] default null,
    match_count integer default 10
)
returns table (
    id uuid,
    document_id uuid,
    original_filename text,
    chunk_index integer,
    chunk_text text,
    page_number integer,
    metadata jsonb,
    similarity double precision
)
language sql
stable
security invoker
as $$
    select
        c.id,
        c.document_id,
        d.original_filename,
        c.chunk_index,
        c.chunk_text,
        c.page_number,
        c.metadata,
        1 - (c.embedding <=> query_embedding) as similarity
    from public.document_chunks c
    join public.documents d on d.id = c.document_id
    where c.user_id = match_user_id
      and d.user_id = match_user_id
      and d.processing_status = 'ready'
      and (match_document_ids is null or c.document_id = any (match_document_ids))
    order by c.embedding <=> query_embedding
    limit greatest(1, least(match_count, 50));
$$;

create or replace function public.search_document_chunks_fts(
    query_text text,
    match_user_id uuid,
    match_document_ids uuid[] default null,
    match_count integer default 10
)
returns table (
    id uuid,
    document_id uuid,
    original_filename text,
    chunk_index integer,
    chunk_text text,
    page_number integer,
    metadata jsonb,
    rank double precision
)
language sql
stable
security invoker
as $$
    select
        c.id,
        c.document_id,
        d.original_filename,
        c.chunk_index,
        c.chunk_text,
        c.page_number,
        c.metadata,
        ts_rank_cd(c.fts, websearch_to_tsquery('english', query_text))::double precision as rank
    from public.document_chunks c
    join public.documents d on d.id = c.document_id
    where c.user_id = match_user_id
      and d.user_id = match_user_id
      and d.processing_status = 'ready'
      and (match_document_ids is null or c.document_id = any (match_document_ids))
      and c.fts @@ websearch_to_tsquery('english', query_text)
    order by rank desc
    limit greatest(1, least(match_count, 50));
$$;
