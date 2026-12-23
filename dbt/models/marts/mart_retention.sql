-- Weekly cohorts. Week n = days 7n to 7n+6 after signup. A cohort shows week n only when all its users had time to reach it.
with weeks as (select unnest(range(0, 13)) as week_n),
cohorts as (select signup_week, count(*) as cohort_size, max(signed_up_at) as last_signup from {{ ref('dim_users') }} group by 1),
seen as (
    select distinct u.signup_week, d.user_id, date_diff('day', u.signed_up_at::date, d.activity_date) // 7 as week_n
    from {{ ref('fct_user_days') }} d join {{ ref('dim_users') }} u using (user_id)
)
select c.signup_week, w.week_n, c.cohort_size, count(s.user_id) as retained_users, count(s.user_id) / c.cohort_size as retention
from cohorts c cross join weeks w left join seen s on s.signup_week = c.signup_week and s.week_n = w.week_n
where c.last_signup::date + 7 * (w.week_n + 1)::int <= date '{{ var("data_end") }}'
group by c.signup_week, w.week_n, c.cohort_size
