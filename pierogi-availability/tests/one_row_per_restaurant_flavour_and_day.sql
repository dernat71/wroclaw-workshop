-- The grain of the output port: one row per day, restaurant and flavour.
select day, restaurant_id, flavour_id, count(*) as n
from {{ ref('availability') }}
group by all
having count(*) > 1
