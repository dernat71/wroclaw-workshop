# talk-with-your-data

Part 4 of the workshop: a **semantic view** on Pierogi Availability in a real Snowflake account, and an **agent**
that answers business questions through it, and only through it. The steps are in
[EXERCISES.md](../EXERCISES.md#part-4--talk-with-your-data-30-minutes).

```
semantic_view.sql   your pair's semantic view: tables, relationships, facts, dimensions, metrics   you run it
agent.sql           your pair's agent, with Cortex Analyst on the semantic view                     you run it
setup.sql           the account: warehouse, databases, one schema per pair, the WORKSHOP role       facilitator
data.sql            the data to load, generated (not in git)                                         facilitator
```

Unlike the rest of the repo, this part runs in Snowflake, not on your laptop: semantic views, Cortex Analyst and
agents are Snowflake features. You work in Snowsight (Projects › Workspaces or Worksheets, and AI & ML › Agents) and
in Snowflake CoWork (ai.snowflake.com, formerly Snowflake Intelligence).

## For the facilitator: the account (the day before, 15 minutes)

1. A Snowflake account with Cortex: a trial works. As ACCOUNTADMIN, run [setup.sql](setup.sql) in a worksheet.
2. Generate the data and load it:
   ```sh
   cd mock-snowflake
   uv run mock_snowflake.py reset
   cd ../pierogi-availability && uv run dbt build
   cd ../mock-snowflake && uv run mock_snowflake.py export     # writes ../talk-with-your-data/data.sql
   ```
   Run `data.sql` in a worksheet as ACCOUNTADMIN. The data is dated relative to the day you export it: export the
   day before or the morning of the session, so "yesterday" and "last week" mean something.
3. Logins: grant the `WORKSHOP` role to the participants' own users, or create one user per pair (end of
   setup.sql). New accounts ask password users for multi-factor authentication at the first login: budget two
   minutes per pair, or do it with them before the session.
4. Dry run as `PAIR_01`: run semantic_view.sql, then agent.sql, then ask the agent "What was the sell-out rate by
   flavour last week?". It should give the same numbers as the query at the end of semantic_view.sql.

Cost: an extra-small warehouse that suspends after a minute, plus the Cortex calls: a few credits for the session.
