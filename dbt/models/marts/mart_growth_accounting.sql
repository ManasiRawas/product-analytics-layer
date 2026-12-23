-- Every weekly active user is new, retained or resurrected. Churned = active last week, not this week.
with active as (select distinct user_id, date_trunc('week', activity_date)::date as week from {{ ref('fct_user_days') }}),
tagged as (
    select a.*, lag(week) over (partition by user_id order by week) as prev, lead(week) over (partition by user_id order by week) as next from active a
), flows as (
    select week, count(*) as active_users, count(*) filter (where prev is null) as new_users, count(*) filter (where prev = week - 7) as retained_users,
           count(*) filter (where prev < week - 7) as resurrected_users
    from tagged group by week
), churn as (select (week + 7)::date as week, count(*) as churned_users from tagged where next is null or next > week + 7 group by 1)
select f.*, coalesce(c.churned_users, 0) as churned_users, (f.new_users + f.resurrected_users) / nullif(c.churned_users, 0) as quick_ratio
from flows f left join churn c using (week)
where f.week < date '{{ var("data_end") }}'
