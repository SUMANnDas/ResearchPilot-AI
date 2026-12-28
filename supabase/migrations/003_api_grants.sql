-- =============================================================================
-- ResearchPilot AI — Migration 003: Explicit Data API Role Grants
-- Required on newer Supabase projects with hardened default public schema ACLs.
-- RLS remains enabled on every table; anon receives no table privileges.
-- =============================================================================

grant usage on schema public to authenticated, service_role;

-- Server-side backend (service_role / secret key)
grant select, insert, update, delete on
    public.profiles,
    public.research_sessions,
    public.documents,
    public.document_chunks,
    public.research_reports,
    public.research_messages,
    public.usage_tracking
to service_role;

grant usage, select on all sequences in schema public to service_role;

grant execute on function public.match_document_chunks(vector, uuid, uuid[], integer) to service_role, authenticated;
grant execute on function public.search_document_chunks_fts(text, uuid, uuid[], integer) to service_role, authenticated;
grant execute on function public.consume_research_quota(uuid, integer) to service_role;

-- Prevent unauthenticated/client roles from invoking quota RPC directly
revoke execute on function public.consume_research_quota(uuid, integer) from public, anon, authenticated;

-- Authenticated end-user role (strictly bounded by RLS policies)
grant select, insert, update on public.profiles to authenticated;
grant select, insert, update, delete on
    public.research_sessions,
    public.documents,
    public.document_chunks,
    public.research_reports,
    public.research_messages
to authenticated;
grant select on public.usage_tracking to authenticated;

-- Ensure anon has no direct access to user tables
revoke all on
    public.profiles,
    public.research_sessions,
    public.documents,
    public.document_chunks,
    public.research_reports,
    public.research_messages,
    public.usage_tracking
from anon;
