-- Portions delivered per restaurant, flavour and day.
select
    restaurant_id,
    flavour_id,
    delivered_at::date as day,
    sum(portions)::integer as portions_delivered,
    max(loaded_at) as loaded_at
from {{ source('kitchen_batches', 'batches') }}
group by all
