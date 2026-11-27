-- Talk with your data, step 3: an agent that answers questions through your semantic view, and only through it.
-- Replace PAIR_01 with your pair's schema everywhere in this file, then run it. The specification between the $$ is
-- YAML: Snowflake can't read variables in it, so the find and replace matters.

use role WORKSHOP;
use warehouse WORKSHOP_WH;
use schema WORKSHOP.PAIR_01;

create or replace agent PIEROGI_AGENT
  comment = 'Answers questions on Pierogi Availability through its semantic view'
  profile = '{"display_name": "Pierogi assistant · PAIR_01"}'
  from specification
$$
models:
  orchestration: auto

instructions:
  response: "Lead with the number. Then say in one sentence which definition, period and filters you used."
  orchestration: "Use pierogi_analyst for every question about deliveries, sales, sell-outs, leftovers, restaurants or flavours. If the semantic view can't answer (costs, margin, customers, weather), say so and stop: never estimate."
  sample_questions:
    - question: "What was the sell-out rate by flavour last week?"
    - question: "How many pierogi did Krasnal Rynek sell yesterday?"
    - question: "Which restaurant wastes the most?"

tools:
  - tool_spec:
      type: cortex_analyst_text_to_sql
      name: pierogi_analyst
      description: "Krasnal Pierogi's availability over the last six weeks: portions delivered, sold and left per day, restaurant and flavour, the sell-out rate and the leftover rate."

tool_resources:
  pierogi_analyst:
    semantic_view: WORKSHOP.PAIR_01.PIEROGI_AVAILABILITY_SV
    execution_environment:
      type: warehouse
      warehouse: WORKSHOP_WH
$$;

-- Optional: put it in Snowflake CoWork too (ai.snowflake.com), next to the other pairs' agents.
alter snowflake intelligence SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT add agent WORKSHOP.PAIR_01.PIEROGI_AGENT;
