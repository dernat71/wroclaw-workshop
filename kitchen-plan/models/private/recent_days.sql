-- The last four days with the same weekday as tomorrow, per restaurant and flavour, read from
-- Pierogi Availability's output port, version 1.
select
    day,
    restaurant_id,
    restaurant_name,
    flavour_id,
    flavour_name,
    portions_sold,
    sold_out_at is not null as sold_out
from {{ source('pierogi_availability', 'availability_v1') }}
where day < current_date
  and day >= current_date - 28
  and dayofweek(day) = dayofweek(current_date + 1)
