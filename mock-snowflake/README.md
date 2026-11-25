# mock-snowflake

The workshop's "Snowflake database": one DuckDB file, `krasnal.duckdb`, and the IT team's loads into it.

```sh
uv run mock_snowflake.py reset     # rebuild: six weeks of history and today up to now
uv run mock_snowflake.py late      # this morning's van is late: today's batches and sales are gone
uv run mock_snowflake.py sky       # a seventh restaurant opens: the cash registers know it, the menu not yet
uv run mock_snowflake.py status    # every schema and table, and how fresh the kitchen data is
```

IT publishes three source-aligned products, each in its public schema:

| Table | What |
|---|---|
| `menu_public.restaurants` | the six restaurants in Wrocław |
| `menu_public.flavours` | the seven flavours; one portion is 10 pierogi |
| `kitchen_batches_public.batches` | one row per batch the kitchen delivers at 6:00, in portions, loaded at 6:20 |
| `sales_public.sales` | portions sold per restaurant, flavour and hour, loaded 20 minutes after the hour |

The data products write their own `<product>_private` and `<product>_public` schemas into the same file with dbt.
The data is dated relative to today, so freshness checks mean something: that is why the file is rebuilt, not
committed. Timestamps carry their time zone (Europe/Warsaw), like `TIMESTAMP_TZ` in Snowflake.
