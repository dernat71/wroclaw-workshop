# Pierogi Availability (the data product)

The workshop's example: a finished data product, with its tests and its contract, to read and run. A
consumer-aligned data product owned by the **Restaurants team** (Agnieszka owns it, Bartek builds it). For every
day, restaurant and flavour: the portions the kitchen delivered, the portions sold, what's left, and when the
flavour sold out.

```
models/sources.yml                 the IT products it reads: menu, kitchen batches, sales
models/private/                    batches, sales_by_hour: built on the way, in pierogi_availability_private
models/public/availability.sql     the output port: table pierogi_availability_public.availability
models/public/availability.yml     the contract's tests, enforced by dbt: shape, column quality, freshness
tests/                             the integrity tests (one row per day, restaurant and flavour; every restaurant
                                   that sells is in the product) and three generic tests for the YAML: less_than,
                                   not_negative, fresher_than
contract/availability-v1.odcs.yaml the contract's metadata (ODCS), for the catalog: owner, uses, readers, promise
```

```sh
uv run dbt build                                                  # build, enforce the contract, run the tests
uv run dbt show -s availability                                   # look at the output port
uv run datacontract lint contract/availability-v1.odcs.yaml       # is the contract valid ODCS?
```

The exercise: [EXERCISES.md](../EXERCISES.md), part 2 (the example).
