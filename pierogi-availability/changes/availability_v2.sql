-- Pierogi Availability v2: for every restaurant, flavour and day, the pierogi delivered, sold and left,
-- and when the flavour sold out. Counted in pierogi, as the head chefs asked: a breaking change for every reader.
with sales as (
    select
        s.restaurant_id,
        s.flavour_id,
        s.day,
        sum(s.portions_sold) as portions_sold,
        min(case when s.sold_so_far >= b.portions_delivered then s.sold_hour + interval 1 hour end) as sold_out_at,
        max(s.loaded_at) as loaded_at
    from {{ ref('sales_by_hour') }} as s
    join {{ ref('batches') }} as b using (restaurant_id, flavour_id, day)
    group by all
)

select
    b.day,
    b.restaurant_id,
    r.restaurant_name,
    b.flavour_id,
    f.flavour_name,
    (b.portions_delivered * f.pierogi_per_portion)::integer as pierogi_delivered,
    (coalesce(s.portions_sold, 0) * f.pierogi_per_portion)::integer as pierogi_sold,
    ((b.portions_delivered - coalesce(s.portions_sold, 0)) * f.pierogi_per_portion)::integer as pierogi_left,
    s.sold_out_at,
    greatest(b.loaded_at, s.loaded_at) as updated_at
from {{ ref('batches') }} as b
left join sales as s using (restaurant_id, flavour_id, day)
join {{ source('menu', 'restaurants') }} as r using (restaurant_id)
join {{ source('menu', 'flavours') }} as f using (flavour_id)
