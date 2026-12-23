-- One row per user. "Activated" has one definition for the whole company: a project and a completed task within {{ var('activation_days') }} days.
select u.*, f.first_project_at, f.first_invite_at, f.first_task_done_at, f.first_automation_at, f.upgraded_at, coalesce(f.mrr, 0) as mrr,
       {{ within('f.first_project_at', var('activation_days')) }} as made_project,
       {{ within('f.first_task_done_at', var('activation_days')) }} as finished_task,
       {{ within('f.first_invite_at', var('activation_days')) }} as invited_teammate,
       {{ within('f.first_project_at', var('activation_days')) }} and {{ within('f.first_task_done_at', var('activation_days')) }} as is_activated,
       u.signed_up_at + interval {{ var('activation_days') }} day <= date '{{ var("data_end") }}' as had_full_window          -- too-new users must not drag the rate down
from {{ ref('stg_users') }} u left join {{ ref('int_first_actions') }} f using (user_id)
