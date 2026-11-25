select restaurant_id, flavour_id, count(*) as n
from {{ ref('cooking_plan') }}
group by all
having count(*) > 1
