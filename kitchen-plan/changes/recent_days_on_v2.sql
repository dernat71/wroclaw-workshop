-- The last four days with the same weekday as tomorrow, per restaurant and flavour, read from
-- Pierogi Availability's output port, version 2 (counted in pierogi).
select
    day,
    restaurant_id,
    restaurant_name,
    flavour_id,
    flavour_name,
    pierogi_sold / 10 as portions_sold,  -- one portion is 10 pierogi (Menu)
    sold_out_at is not null as sold_out
from {{ source('pierogi_availability', 'availability_v2') }}
where day < current_date
  and day >= current_date - 28
  and dayofweek(day) = dayofweek(current_date + 1)
