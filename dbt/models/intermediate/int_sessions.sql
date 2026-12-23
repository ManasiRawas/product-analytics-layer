-- A new session starts after {{ var('session_gap_minutes') }} minutes without activity.
with gaps as (
    select *, case when event_ts - lag(event_ts) over (partition by user_id order by event_ts, event_id) <= interval {{ var('session_gap_minutes') }} minute then 0 else 1 end as is_new
    from {{ ref('stg_events') }}
), numbered as (
    select *, sum(is_new) over (partition by user_id order by event_ts, event_id rows unbounded preceding) as session_no from gaps
)
select user_id || '-' || session_no as session_id, user_id, min(event_ts) as started_at, max(event_ts) as ended_at, count(*) as events,
       count(*) filter (where event_name in ('task_created', 'task_completed', 'comment_added', 'file_uploaded', 'project_created', 'automation_created')) as core_actions
from numbered group by all
