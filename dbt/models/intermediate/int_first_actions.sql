select user_id,
       min(event_ts) filter (where event_name = 'project_created') as first_project_at,
       min(event_ts) filter (where event_name = 'teammate_invited') as first_invite_at,
       min(event_ts) filter (where event_name = 'task_completed') as first_task_done_at,
       min(event_ts) filter (where event_name = 'automation_created') as first_automation_at,
       min(event_ts) filter (where event_name = 'plan_upgraded') as upgraded_at,
       max(json_extract(properties, '$.mrr')::int) filter (where event_name = 'plan_upgraded') as mrr
from {{ ref('stg_events') }} group by user_id
