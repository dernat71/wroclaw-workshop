# ODCS v3.2 fields for a metadata contract

What each field is for and how to fill it, from the standard
([bitol-io.github.io/open-data-contract-standard](https://bitol-io.github.io/open-data-contract-standard/latest/))
and current practice (Fowler's *Data Contracts*, Entropy Data, Andrew Jones, Jean-Georges Perrin).

## Contents

- Fundamentals
- Description
- Team, roles, support
- Servers and schema
- Service levels
- Versions and status
- What makes a contract bad

## Fundamentals

| Field | Rule |
|---|---|
| `apiVersion` | `v3.2.0` |
| `kind` | `DataContract` |
| `id` | Stable for the life of the product, no version in it. No `. # / \ @ ! % & ^` or spaces. Convention here: `krasnal-<product>`. |
| `name` | The product's name as people say it ("Demand Forecast"), not the table name. |
| `version` | `1.0.0` for a first contract. |
| `status` | `draft` until the owner confirms, then `active`; later `deprecated`, `retired`. |
| `domain` | The business domain that owns it (restaurants, kitchen, finance, marketing). |
| `tags` | A few lowercase words people would search the catalog with. |

Leave out `dataProduct` (deprecated since v3.1).

## Description

Three short paragraphs a reader acts on. Be concrete and measurable: "rebuilt nightly at 3:00, so not for intraday
decisions" rather than "updated regularly".

- `purpose`: the decision the data serves, who makes it, and the grain (one row per what).
- `usage`: the intended uses, by whom, and how to read it (the table, not the private schema). Uses the owner has
  agreed to, with their conditions ("tell the owner before a promotion").
- `limitations`: what it is not for and why, known gaps (horizon, missing inputs, cold start), personal data or
  not, units.

## Team, roles, support

- `team`: an object, `name` plus `members`. At least one member with `role: owner`; add the builder
  (`role: developer`). `username` is an email.
- `roles`: who may read, as roles, not people. `role` (the warehouse role, e.g. `<PRODUCT>_READER`), `access: read`,
  a `description` of the uses it is granted for, `firstLevelApprovers` (who approves a new reader).
- `support`: at least one channel: `channel`, `tool` (teams, email, ticket), `scope` (`issues` for questions and
  incidents, `announcements` for changes), a `description`. Say who covers when the usual person is away.

## Servers and schema

- `servers`: one entry per environment, with the fields its type needs and no secrets. Here: `type: duckdb`,
  `database: ../mock-snowflake/krasnal.duckdb`, `schema: <product>_public`.
- `schema`: one entry per table of the output port: `name` and `physicalName` (the table), `physicalType: table`,
  a `description` with the grain, and `authoritativeDefinitions` pointing to dbt:
  - `type: implementation`, `url: ../models/public/<table>.yml` (columns, types, tests), if it exists;
  - `type: transformationImplementation`, `url: ../models/public/<table>.sql` (how it is built).
  No `properties`: the columns live in dbt.

## Service levels

`slaProperties`, each with a `description` in words a reader understands:

- `freshness`: how old the data may be when it is read. `value`, `unit` (`h`, `d`), `element: <table>.<timestamp
  column>`. Derive it from when readers need it and when the job runs (job at 3:00, read at 3:45: the data is at most
  about a day old, and must be rebuilt by 3:45).
- `frequency`: how often it is rebuilt (`value: 1`, `unit: d`).
- `retention`: how far back the data goes, if it matters to readers.

In this workspace the contract states the service levels and dbt checks them: a freshness promise is kept by a
freshness test on the same column in the dbt YAML (see `fresher_than` in pierogi-availability).

## Versions and status

- Major (`2.0.0`): a breaking change for readers, including a change of meaning (a unit, a grain) even if the
  columns look the same. A new major version is a new file, `<table>-v2.odcs.yaml`, next to v1.
- Minor (`1.1.0`): something added (a new use, a new table).
- Patch (`1.0.1`): wording, a support channel.

## What makes a contract bad

- An owner, a reader or a service level nobody confirmed. Ask; leave `TODO:` if there is no answer.
- Vague words: "regularly", "near real time", "high quality".
- Restating the columns: they are in dbt, and two copies drift apart.
- Written by the producer alone: the uses should be the ones readers actually have.
- A promise nothing checks: run `datacontract lint` in CI, and keep every promise with a dbt test.
