-- The kitchen cooks at most 300 portions of a flavour for a restaurant. More means the input changed meaning.
select *
from {{ ref('cooking_plan') }}
where portions_to_cook > 300
