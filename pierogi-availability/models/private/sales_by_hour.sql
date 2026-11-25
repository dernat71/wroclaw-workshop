-- Portions sold per restaurant, flavour and hour, with the running total of the day.
select
    restaurant_id,
    flavour_id,
    sold_hour::date as day,
    sold_hour,
    portions_sold,
    sum(portions_sold) over (
        partition by restaurant_id, flavour_id, sold_hour::date order by sold_hour
    ) as sold_so_far,
    loaded_at
from {{ source('sales', 'sales') }}
