# Pierogi Availability (producer)

A consumer-aligned data product owned by the **Restaurants team** (Agnieszka owns it, Bartek builds it). For every
day, restaurant and flavour: the portions the kitchen delivered, the portions sold, what's left, and when the
flavour sold out.

```
models/sources.yml            the IT products it reads: menu, kitchen batches, sales
models/private/               batches, sales_by_hour: built on the way, in pierogi_availability_private
models/public/availability    the output port, in pierogi_availability_public
contract/                     the data contract of the output port (ODCS): part 1
  availability-v1.odcs.yaml   the main file, version 1 of the output port
  definitions/                shared column definitions it points to (restaurant, flavour)
changes/                      part 4: the quick fix, and v2 in pierogi
```

```sh
uv run dbt build                                                  # build and test
uv run dbt show -s availability                                   # look at the output port
uv run datacontract test contract/availability-v1.odcs.yaml       # does the data keep the contract?
```

The exercise is in the workshop's [README](../README.md), parts 1 and 4.
