-- Talk with your data, step 1: your pair's semantic view on Pierogi Availability.
-- Replace PAIR_01 with your pair's schema everywhere in this file (find and replace), then run it all.
--
-- A semantic view says once what the business words mean: which tables, how they join, what a "sold out" or a
-- "week" is. Snowflake keeps it next to the data; SQL, Cortex Analyst and agents all read the same definitions.

use role WORKSHOP;
use warehouse WORKSHOP_WH;
use schema WORKSHOP.PAIR_01;

create or replace semantic view PIEROGI_AVAILABILITY_SV

  -- 1. Logical tables: the product's output port and the menu, each with its key.
  tables (
    availability as KRASNAL.PIEROGI_AVAILABILITY_PUBLIC.AVAILABILITY
      primary key (day, restaurant_id, flavour_id)
      with synonyms ('stock', 'availability', 'pierogi left')
      comment = 'One row per day, restaurant and flavour: the portions the kitchen delivered at 6:00, sold and left.',
    restaurants as KRASNAL.MENU_PUBLIC.RESTAURANTS
      primary key (restaurant_id)
      with synonyms ('shops', 'locations')
      comment = 'Krasnal''s six restaurants in Wrocław, open 11:00 to 21:00.',
    flavours as KRASNAL.MENU_PUBLIC.FLAVOURS
      primary key (flavour_id)
      with synonyms ('fillings', 'pierogi types')
      comment = 'The seven flavours on the menu. One portion is 10 pierogi.'
  )

  -- 2. Relationships: how they join.
  relationships (
    availability_to_restaurants as availability (restaurant_id) references restaurants,
    availability_to_flavours as availability (flavour_id) references flavours
  )

  -- 3. Facts: values on one row, before any aggregation.
  facts (
    availability.delivered as portions_delivered comment = 'Portions the kitchen delivered that morning.',
    availability.sold as portions_sold comment = 'Portions sold that day (so far, for today).',
    availability.left_over as portions_left comment = 'Portions delivered minus portions sold.',
    availability.sold_out as iff(sold_out_at is not null, 1, 0)
      comment = '1 when the flavour sold its last portion before closing (21:00) that day, else 0.'
  )

  -- 4. Dimensions: what you group and filter by.
  dimensions (
    availability.day as day comment = 'The day the kitchen delivered and the restaurant sold.',
    availability.week as date_trunc('week', day) comment = 'The Monday of the week: a week runs Monday to Sunday.',
    availability.sold_out_at as sold_out_at comment = 'When the last portion sold. Empty if the flavour did not sell out.',
    restaurants.restaurant_name as restaurant_name
      with synonyms = ('restaurant', 'shop') comment = 'The restaurant, for instance Krasnal Rynek.',
    restaurants.district as district comment = 'The district of Wrocław the restaurant is in.',
    flavours.flavour_name as flavour_name
      with synonyms = ('flavour', 'filling') comment = 'The flavour in English, for instance Potato and cheese.',
    flavours.flavour_name_pl as flavour_name_pl comment = 'The flavour in Polish, as on the menu, for instance Ruskie.',
    flavours.is_vegetarian as is_vegetarian comment = 'True for the vegetarian flavours.'
  )

  -- 5. Metrics: the business definitions, written once. This is where "sold out" stops meaning three things.
  metrics (
    availability.portions_delivered as sum(availability.delivered) comment = 'Portions delivered.',
    availability.portions_sold as sum(availability.sold)
      with synonyms = ('sales', 'portions sold') comment = 'Portions sold.',
    availability.pierogi_sold as sum(availability.sold) * 10
      comment = 'Pierogi sold: one portion is 10 pierogi.',
    availability.sell_out_rate as avg(availability.sold_out)
      with synonyms = ('sold-out rate', 'stock-out rate', 'sold out %')
      comment = 'Share of flavour-days (one flavour in one restaurant on one day) that sold out before closing. The company-wide definition: not per restaurant-day, not before 19:00.',
    availability.leftover_rate as sum(availability.left_over) / nullif(sum(availability.delivered), 0)
      with synonyms = ('waste', 'waste rate', 'leftovers')
      comment = 'Share of delivered portions left at the end of the day.'
  )

  comment = 'Pierogi Availability: the Restaurants team''s data product, owner Agnieszka. Its semantics output port.'

  ai_sql_generation 'A week runs Monday to Sunday; "last week" is the last full one. Report quantities in portions unless the user asks for pierogi (1 portion = 10 pierogi). Today''s row is incomplete until the restaurants close at 21:00: leave today out of rates unless asked. Show rates as percentages with no decimals.';

-- Check it: the sell-out rate by flavour, last full week.
select * from semantic_view(
  PIEROGI_AVAILABILITY_SV
  metrics availability.sell_out_rate, availability.portions_sold
  dimensions flavours.flavour_name
  where availability.week = dateadd('week', -1, date_trunc('week', current_date()))
)
order by sell_out_rate desc;

-- Step 4 (stretch): the kitchen counts a flavour as sold out only when it ran out before 19:00, when the evening van
-- can't help any more. Don't change what "sell-out rate" means: give the kitchen's number its own name. Add these two
-- lines to the view above (the fact under facts, the metric under metrics), run it again, and ask your agent.
--   availability.sold_out_early as iff(sold_out_at is not null and hour(sold_out_at) < 19, 1, 0)
--     comment = '1 when the flavour sold out before 19:00, too early for the evening van.',
--   availability.early_sell_out_rate as avg(availability.sold_out_early)
--     with synonyms = ('kitchen sell-out rate') comment = 'Share of flavour-days that sold out before 19:00.',
