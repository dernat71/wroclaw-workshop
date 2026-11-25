# Kitchen Plan (consumer)

A consumer-aligned data product owned by the **Kitchen team**: how many portions of each flavour to cook for
tomorrow, per restaurant. It takes the usual sales of the last four same weekdays from Pierogi Availability, and
adds a margin when the flavour sold out (a sold-out day hides demand).

It reads Pierogi Availability's **output port** (`pierogi_availability_public.availability`) as a dbt source,
never its private schema, and builds its own pair of schemas.

```
models/sources.yml            Pierogi Availability's output port: part 2, TODO 2.1
models/private/recent_days    the last four same weekdays, from the output port
models/public/cooking_plan    the output port: tomorrow's plan, for the head chefs at 18:00
changes/                      part 4: moving to Pierogi Availability v2
```

```sh
uv run dbt build
uv run dbt source freshness
uv run dbt show -s cooking_plan
uv run datacontract test ../pierogi-availability/contract/availability.v1.odcs.yaml    # the producer's promise
```

The exercise is in the workshop's [README](../README.md), parts 2 and 4.
