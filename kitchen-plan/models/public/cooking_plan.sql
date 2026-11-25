-- Tomorrow's cooking plan: portions to cook per restaurant and flavour, in trays of 5.
-- The usual sales of the last four same weekdays, plus a margin when the flavour sold out:
-- a sold-out day hides demand (nobody can buy what is gone).
with usual as (
    select
        restaurant_id,
        restaurant_name,
        flavour_id,
        flavour_name,
        avg(portions_sold) as usual_portions_sold,
        count(*) filter (where sold_out) as sold_out_days
    from {{ ref('recent_days') }}
    group by all
)

select
    current_date + 1 as plan_for,
    restaurant_id,
    restaurant_name,
    flavour_id,
    flavour_name,
    round(usual_portions_sold, 1)::decimal(6, 1) as usual_portions_sold,
    sold_out_days::integer as sold_out_days,
    (ceil(usual_portions_sold * case when sold_out_days >= 2 then 1.25 when sold_out_days = 1 then 1.1 else 1.0 end / 5) * 5)::integer
        as portions_to_cook,
    now() as planned_at
from usual
