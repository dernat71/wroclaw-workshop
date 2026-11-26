-- TODO: weather + match days (Ola)
-- same weekday avg over last N weeks, bumped when sold out (demand censored)
with days as (
    select (current_date + i::integer)::date as fcst_dt
    from range(1, {{ var('horizon_days') }} + 1) as t(i)
),

hist as (
    select
        d.fcst_dt,
        h.rest_id,
        h.flav_id,
        h.qty_sold,
        h.so_flag
    from days as d
    join {{ ref('int_daily_sales') }} as h
        on dayofweek(h.dt) = dayofweek(d.fcst_dt)
       and h.dt >= current_date - 7 * {{ var('history_weeks') }}
)

select
    fcst_dt,
    rest_id,
    flav_id,
    round(avg(qty_sold) * case when bool_or(so_flag) then 1.15 else 1.0 end)::integer as qty_fcst,
    min(qty_sold)::integer as qty_lo,
    round(max(qty_sold) * case when bool_or(so_flag) then 1.15 else 1.0 end)::integer as qty_hi,
    count(*)::integer as n_obs,
    bool_or(so_flag) as so_flag,
    now() as run_ts
from hist
group by fcst_dt, rest_id, flav_id
