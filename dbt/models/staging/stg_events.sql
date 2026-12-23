select e.event_id, e.user_id, e.event_ts, e.event_name, e.properties
from {{ source('raw', 'events_valid') }} e
join {{ ref('stg_users') }} using (user_id)
qualify row_number() over (partition by e.event_id order by e.event_ts) = 1          -- the app resends events when offline
