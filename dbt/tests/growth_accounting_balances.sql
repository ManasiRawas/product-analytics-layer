-- active = new + retained + resurrected, and last week's users are either retained or churned
select * from (select *, lag(active_users) over (order by week) as before from {{ ref('mart_growth_accounting') }})
where active_users <> new_users + retained_users + resurrected_users or before <> retained_users + churned_users
