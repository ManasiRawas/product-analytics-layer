with weekly as (
    select date_trunc('week', event_ts)::date as week, event_name as feature, count(distinct user_id) as users, count(*) as uses
    from {{ ref('stg_events') }} where event_name not in ('signed_up', 'session_started', 'plan_upgraded') group by all
)
select w.*, g.active_users, w.users / g.active_users as adoption from weekly w join {{ ref('mart_growth_accounting') }} g using (week)
