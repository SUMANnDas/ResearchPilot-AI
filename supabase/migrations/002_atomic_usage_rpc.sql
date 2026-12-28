-- =============================================================================
-- ResearchPilot AI — Migration 002: Atomic Daily Usage Quota RPC
-- Prevents race conditions bypassing the server-side daily research limit.
-- =============================================================================

create or replace function public.consume_research_quota(
    p_user_id uuid,
    p_daily_limit integer
)
returns table (
    allowed boolean,
    research_requests integer,
    remaining integer
)
language plpgsql
security definer set search_path = public
as $$
declare
    v_count integer;
begin
    insert into public.usage_tracking (user_id, usage_date, research_requests, embedding_usage)
    values (p_user_id, current_date, 0, 0)
    on conflict (user_id, usage_date) do nothing;

    update public.usage_tracking
    set research_requests = usage_tracking.research_requests + 1,
        updated_at = now()
    where user_id = p_user_id
      and usage_date = current_date
      and usage_tracking.research_requests < p_daily_limit
    returning usage_tracking.research_requests into v_count;

    if found then
        return query select true, v_count, greatest(0, p_daily_limit - v_count);
    else
        select ut.research_requests into v_count
        from public.usage_tracking ut
        where ut.user_id = p_user_id
          and ut.usage_date = current_date;
        return query select false, coalesce(v_count, p_daily_limit), 0;
    end if;
end;
$$;
