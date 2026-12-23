-- Which first-week behaviours go with staying? Compares week-4 retention with and without each one.
-- This shows correlation only: keen users do more AND stay longer. Use it to choose experiments, not to claim causes.
with base as (
    select u.user_id, u.made_project, u.finished_task, u.invited_teammate,
           (select count(*) from {{ ref('fct_user_days') }} d where d.user_id = u.user_id and d.activity_date < u.signed_up_at::date + 7) >= 3 as active_3_days,
           exists (select 1 from {{ ref('fct_user_days') }} d where d.user_id = u.user_id and date_diff('day', u.signed_up_at::date, d.activity_date) between 28 and 34) as retained
    from {{ ref('dim_users') }} u where u.signed_up_at::date + 35 <= date '{{ var("data_end") }}'
), long as (
    {% for s in ['made_project', 'finished_task', 'invited_teammate', 'active_3_days'] %}
    select '{{ s }}' as signal, {{ s }} as did_it, retained from base {% if not loop.last %}union all{% endif %}
    {% endfor %}
)
select signal, count(*) filter (where did_it) as users_with, count(*) filter (where not did_it) as users_without, avg(did_it::int) as share_doing_it,
       avg(retained::int) filter (where did_it) as retention_with, avg(retained::int) filter (where not did_it) as retention_without
from long group by signal
