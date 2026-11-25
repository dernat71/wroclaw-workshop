# Wrocław workshop: data products, contracts and an app

A hands-on afternoon on three things: a **data contract** between a producer and a consumer, what happens when the
producer **breaks** it, and a **Streamlit app** on top of a product's output port.

It continues the story of the morning. Krasnal Pierogi runs six pierogi restaurants in Wrocław with one central
kitchen. The Restaurants team owns **Pierogi Availability**: the portions each restaurant received, sold and has
left, per flavour and day. Today you finish its contract, plug a second product onto it, build its app, and then
the head chefs ask for something that breaks everything.

You won't write SQL today: the models and the integrity tests are done. You write dbt configuration (YAML), a
contract (YAML) and an app (Python).

**What to do, step by step: [EXERCISES.md](EXERCISES.md).** This README explains the ideas and the setup.

## What a data contract is, here

A data product's contract is the sum of two things, each written once:

| | What it says | Where it lives | What it's for |
|---|---|---|---|
| **The metadata** | what the product is: purpose and uses, the people who own it, who may read it (roles), where it lives (the schema), the service level (freshness), support | `contract/availability-v1.odcs.yaml`, in the Open Data Contract Standard (ODCS) | it is moved to and shown in the catalog (Atlan), so readers know what they can rely on |
| **The tests** | that what you expose is right: the shape (columns and types), the quality of each column, and the rules that span several columns or tables (integrity) | dbt: `models/public/availability.yml` for the shape and the column tests, `tests/` for the rules across tables | they run at every build, before readers see the data: you don't break other people's things, and you stay aligned with what you promised |

The metadata is the promise, the tests keep it. Nothing is written twice: the team already works in dbt, so the
tests stay there, and the contract points to the dbt YAML for the columns.

## The workspace

```
wroclaw-workshop/
├── mock-snowflake/          the "Snowflake database": one DuckDB file, and the IT team's loads
├── pierogi-availability/    PRODUCER  dbt project, Restaurants team       you write its contract
├── kitchen-plan/            CONSUMER  dbt project, Kitchen team           reads Pierogi Availability's output port
└── availability-app/        APP       Streamlit, Restaurants team         reads the same output port, through the contract
```

Every folder is an independent project, with its own `pyproject.toml`, its own virtual environment and its own
commands: run them from inside the folder. Nothing is shared but the database, exactly like products on the
platform.

The database follows the platform's layout: one database, a **pair of schemas per product**.

| Schema | Written by | Read by |
|---|---|---|
| `menu_public`, `kitchen_batches_public`, `sales_public` | IT (`mock_snowflake.py`), the source-aligned products | Pierogi Availability |
| `pierogi_availability_private` | `pierogi-availability`: what dbt builds on the way | nobody else |
| `pierogi_availability_public` | `pierogi-availability`: the output port, under the contract | Kitchen Plan, the app |
| `kitchen_plan_private`, `kitchen_plan_public` | `kitchen-plan` | the head chefs |

On Snowflake the same split is enforced by roles: Kitchen Plan's role gets the reader role of
`PIEROGI_AVAILABILITY_PUBLIC`, never its writer. Here it is a rule you keep yourself.

## Before you start (10 minutes)

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs Python 3.12 for you), Git and
VS Code with the Python and YAML (Red Hat) extensions.

```sh
git clone https://github.com/dernat71/wroclaw-workshop.git
cd wroclaw-workshop
code wroclaw-workshop.code-workspace      # or open the folder in VS Code

cd mock-snowflake
uv run mock_snowflake.py reset            # builds krasnal.duckdb: six weeks of history, today up to now
cd ../pierogi-availability
uv run dbt build                          # the producer builds: 2 views, 1 table, 3 tests, all green
cd ../kitchen-plan && uv sync             # the consumer installs (it won't build yet: that's part 2)
cd ../availability-app && uv sync         # the app installs
```

The first `uv run` in each folder installs its packages, which takes a minute. Work in pairs, on one laptop.

## The exercise

**[EXERCISES.md](EXERCISES.md)**: four parts, what to do, where the TODOs are, and when each part is done.

## When does the contract run?

On the platform, dbt runs inside Snowflake (a dbt project in Snowflake, scheduled with a task). The technical half
of the contract runs with it; the metadata half is published, and only its freshness promise needs a check of its own.

| When | What runs | Where | What it catches |
|---|---|---|---|
| A change is proposed (merge request) | `dbt build` on a test environment, `datacontract lint` | CI (the repository's pipeline) | a wrong shape, broken tests, an invalid contract |
| The change is merged | the contract is published to the catalog | the platform (to Atlan) | readers see the owner, the uses, the promise |
| Every build | `dbt build`: the enforced contract before the table is built, the quality and integrity tests after | Snowflake, in the dbt project's scheduled run | a wrong shape, broken quality and integrity rules |
| Between builds | the freshness promise (and volumes) on the output port | Snowflake data metric functions (`FRESHNESS` with an expectation, on a schedule, with an alert), or `datacontract test` from a scheduled CI job | late or missing data: the service level |
| On the reader's side | `dbt source freshness`, the reader's own tests | the consumer's dbt run | the promise, as the reader sees it |
| Retirement | `status: deprecated`, the `deprecation_date`, who still reads it | the contract, dbt, Snowflake's access history | readers left behind |

One detail: `dbt build` tests a table after building it. To keep bad data from readers, build and test in the
private schema, and publish to the public one only when the tests are green.

## When something goes wrong

- **`Could not set lock on file`**: two programs write to `krasnal.duckdb` at once. Wait for the other command to
  finish. The app opens the file for a split second per query, so a retry works.
- **The data looks old**, or today is empty: `uv run mock_snowflake.py reset` in `mock-snowflake/`, then
  `uv run dbt build` in each dbt project.
- **Lost?** The `solution` branch has parts 1 to 3 done: `git diff main solution -- pierogi-availability`.

## Commands

| Where | Command | What it does |
|---|---|---|
| `mock-snowflake` | `uv run mock_snowflake.py reset \| late \| sky \| status` | rebuild the sources, make the van late, open the Sky Tower, show what's in the database |
| dbt projects | `uv run dbt build` | build the models and run the tests |
| | `uv run dbt show -s <model>` | look at a model's rows |
| | `uv run dbt source freshness` | check the sources' freshness |
| producer | `uv run datacontract lint contract/availability-v1.odcs.yaml` | is the contract valid ODCS? |
| | `uv run datacontract test contract/availability-v1.odcs.yaml` | is the data as fresh as promised? |
| app | `uv run streamlit run app.py` | run the app on http://localhost:8501 |
