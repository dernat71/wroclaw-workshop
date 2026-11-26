-- portions sold + delivered per rest/flav/day, so_flag = ran out
select
    b.restaurant_id as rest_id,
    b.flavour_id as flav_id,
    b.delivered_at::date as dt,
    sum(b.portions)::integer as qty_dlv,
    coalesce(max(s.qty_sold), 0)::integer as qty_sold,
    coalesce(max(s.qty_sold), 0) >= sum(b.portions) as so_flag
from {{ source('kitchen_batches', 'batches') }} as b
left join (
    select restaurant_id, flavour_id, sold_hour::date as dt, sum(portions_sold) as qty_sold
    from {{ source('sales', 'sales') }}
    group by all
) as s
    on s.restaurant_id = b.restaurant_id and s.flavour_id = b.flavour_id and s.dt = b.delivered_at::date
where b.delivered_at::date < current_date
group by all
