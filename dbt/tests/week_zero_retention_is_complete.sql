select * from {{ ref('mart_retention') }} where week_n = 0 and retained_users <> cohort_size
