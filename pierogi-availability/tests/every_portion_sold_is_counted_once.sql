-- An integrity check: a query across tables. The model joins sales to batches and to Menu, and a join can drop or
-- double rows without any error. So day by day, the portions sold in the output port must add up to what the cash
-- registers sold. The test returns the days where they don't: no row, no problem.
with availability as (
    select day, sum(portions_sold) as sold
    from {{ ref('availability') }}
    group by day
),

registers as (
    select sold_hour::date as day, sum(portions_sold) as sold
    from {{ source('sales', 'sales') }}
    group by 1
)

select day, availability.sold as in_availability, registers.sold as in_the_registers
from availability
full join registers using (day)
where coalesce(availability.sold, 0) <> coalesce(registers.sold, 0)  -- before 11:00, today has deliveries but no sales yet
