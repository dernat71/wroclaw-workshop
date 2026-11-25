# Pierogi Availability (producer)

A consumer-aligned data product owned by the **Restaurants team** (Agnieszka owns it, Bartek builds it). For every
day, restaurant and flavour: the portions the kitchen delivered, the portions sold, what's left, and when the
flavour sold out.

```
models/sources.yml                 the IT products it reads: menu, kitchen batches, sales
models/private/                    batches, sales_by_hour: built on the way, in pierogi_availability_private
models/public/availability_v1.sql  the output port, version 1: table pierogi_availability_public.availability_v1
models/public/availability.yml     the technical contract, enforced by dbt: columns, types, tests (part 1)
tests/generic/                     two tests for the YAML: less_than, not_negative
datacontract.yaml                  the promise around it (ODCS): owner, uses, access, freshness, support (part 1)
changes/                           part 4: the quick fix, and v2 in pierogi
```

```sh
uv run dbt build                  # build, enforce the contract, run the tests
uv run dbt show -s availability   # look at the output port
uv run datacontract test          # does the data keep the promise (freshness)?
```

The exercise is in the workshop's [README](../README.md), parts 1 and 4.
