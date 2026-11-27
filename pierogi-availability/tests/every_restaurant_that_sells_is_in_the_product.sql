-- An integrity check across tables: every restaurant the cash registers know is in the product. The model joins
-- sales to Menu's restaurants, and that join drops, without any error, every row of a restaurant Menu doesn't list
-- yet. The test returns the restaurants that sell but are missing from the product: no row, no problem.
select distinct restaurant_id
from {{ source('sales', 'sales') }}
where restaurant_id not in (select restaurant_id from {{ ref('availability') }})
