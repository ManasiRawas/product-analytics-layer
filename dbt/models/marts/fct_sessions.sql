select s.*, s.started_at::date as session_date, date_diff('second', s.started_at, s.ended_at) / 60.0 as minutes
from {{ ref('int_sessions') }} s
