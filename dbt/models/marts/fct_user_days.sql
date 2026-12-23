-- One row per user and active day: the base for active users, stickiness and retention.
select md5(user_id || started_at::date::varchar) as user_day_id, user_id, started_at::date as activity_date, count(*) as sessions, sum(core_actions) as core_actions
from {{ ref('int_sessions') }} group by all
