select * from {{ ref('fct_sessions') }} where user_id like 'QA%'
