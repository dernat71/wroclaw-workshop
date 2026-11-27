-- Talk with your data: the facilitator's setup, run once in a Snowflake worksheet as ACCOUNTADMIN, the day before.
-- It creates a warehouse, the KRASNAL database (the data products, read-only for the room), a WORKSHOP database with
-- one schema per pair, and a WORKSHOP role that may read KRASNAL, create semantic views and agents in WORKSHOP, and
-- use Cortex. Then run data.sql (from `uv run mock_snowflake.py export` in mock-snowflake/) to load the data.
-- Rerunnable. Nothing here is a secret: passwords for pair users are chosen by you, at the end.

use role ACCOUNTADMIN;

-- Cortex: agents and Cortex Analyst need a model your region may not host. Allow cross-region inference.
alter account set CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';

-- An extra-small warehouse that sleeps after a minute: the whole session costs a few credits.
create warehouse if not exists WORKSHOP_WH
  warehouse_size = XSMALL auto_suspend = 60 auto_resume = true initially_suspended = true;

create role if not exists WORKSHOP;
grant role WORKSHOP to role SYSADMIN;
grant usage on warehouse WORKSHOP_WH to role WORKSHOP;
grant database role SNOWFLAKE.CORTEX_USER to role WORKSHOP;

-- The data products, as on the platform: one schema per product's output port. data.sql fills them.
create database if not exists KRASNAL comment = 'Krasnal Pierogi: the workshop''s data products (read-only for the room)';
create schema if not exists KRASNAL.MENU_PUBLIC;
create schema if not exists KRASNAL.PIEROGI_AVAILABILITY_PUBLIC;
grant usage on database KRASNAL to role WORKSHOP;
grant usage on all schemas in database KRASNAL to role WORKSHOP;
grant select on all tables in database KRASNAL to role WORKSHOP;
grant select on future tables in database KRASNAL to role WORKSHOP;

-- One schema per pair, where each pair creates its semantic view and its agent. Twelve by default.
create database if not exists WORKSHOP comment = 'Talk with your data: one schema per pair';
grant usage on database WORKSHOP to role WORKSHOP;
execute immediate $$
begin
  for i in 1 to 12 do
    let s varchar := 'WORKSHOP.PAIR_' || lpad(to_varchar(i), 2, '0');
    execute immediate 'create schema if not exists ' || s;
    execute immediate 'grant usage, create semantic view, create agent, create view on schema ' || s || ' to role WORKSHOP';
  end for;
  return 'twelve pair schemas ready';
end;
$$;

-- Snowflake CoWork (formerly Snowflake Intelligence): let pairs add their agent to the chat at ai.snowflake.com.
create snowflake intelligence if not exists SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT;
grant usage on snowflake intelligence SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT to role WORKSHOP;
grant modify on snowflake intelligence SNOWFLAKE_INTELLIGENCE_OBJECT_DEFAULT to role WORKSHOP;

-- Who logs in: either give the participants' own users the role ...
--   grant role WORKSHOP to user <their_user>;
-- ... or create one user per pair (uncomment, pick the passwords yourself, hand them out on paper). New accounts
-- require multi-factor authentication for password users: each pair enrols an authenticator at the first login.
--   create user if not exists PAIR_01 password = '<choose>' default_role = WORKSHOP
--     default_warehouse = WORKSHOP_WH default_namespace = WORKSHOP.PAIR_01 must_change_password = false;
--   grant role WORKSHOP to user PAIR_01;

-- To use the role yourself for the dry run:
--   grant role WORKSHOP to user <you>;
-- Then: run data.sql, then semantic_view.sql and agent.sql as PAIR_01, and ask the agent a question.
