select user_id, created_at as signed_up_at, date_trunc('week', created_at)::date as signup_week, channel, country, platform, company_size
from {{ source('raw', 'users') }}
where email not like '%@loopdesk.test'          -- internal test accounts would inflate every metric
