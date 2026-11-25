# Wrocław workshop: data products, contracts and an app

A hands-on afternoon on three things: a **data contract** between a producer and a consumer, what happens when the
producer **breaks** it, and a **Streamlit app** on top of a product's output port.

It continues the story of the morning. Krasnal Pierogi runs six pierogi restaurants in Wrocław with one central
kitchen. The Restaurants team owns **Pierogi Availability**: the portions each restaurant received, sold and has
left, per flavour and day. Today you finish its contract, plug a second product onto it, build its app, and then
the head chefs ask for something that breaks everything.

You won't write SQL today: the models and the integrity tests are done. You write dbt configuration (YAML), a
contract (YAML) and an app (Python).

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

## Part 1 · The producer writes its contract (45 minutes)

In `pierogi-availability/`. The product works and its table is built, but it promises nothing.

1. **The tests, in dbt: the shape first.** In `models/public/availability.yml`: the type and `not_null` constraint of
   each column (TODO 1.1), three tests (TODO 1.2), then switch on enforcement (TODO 1.3). Build after each step:
   `uv run dbt build`.
2. **Break it on purpose.** In `models/public/availability.sql`, cast `portions_left` to `::varchar` instead of
   `::integer` and build again. What stops, and when? Put it back.
3. **Integrity: a test across tables.** Two tests check the product against other tables: `relationships` on
   `restaurant_id` (every restaurant exists in Menu) and `tests/every_portion_sold_is_counted_once.sql` (day by day,
   the portions sold add up to what the cash registers sold). Read them, then open a restaurant at the Sky Tower,
   which IT added to the kitchen and the cash registers but not yet to the menu:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py sky
   uv run dbt build
   ```
   Every column is valid and every restaurant is known, yet one test fails. Which one, and what did the product do
   with the Sky Tower's sales? Then `uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build`.
4. **The metadata, in the contract.** In `contract/availability-v1.odcs.yaml`, TODO 1 to 6: the owner, the purpose and intended uses, who may
   read it, the freshness promise, where to ask. The owner's card from module 2 has most of the answers. Then:
   ```sh
   uv run datacontract lint contract/availability-v1.odcs.yaml      # is it a valid contract?
   uv run datacontract test contract/availability-v1.odcs.yaml      # is the data as fresh as promised?
   ```
5. **The van is late.** Make this morning's delivery disappear, rebuild, and test the contract again:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py late
   uv run dbt build
   uv run datacontract test contract/availability-v1.odcs.yaml
   uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build     # back to normal
   ```
   dbt is green and the contract is red: the data is valid, it's just not the data the readers were promised.

## Part 2 · The consumer reads through the contract (20 minutes)

In `kitchen-plan/`. The Kitchen team plans tomorrow's cooking from the last four same weekdays, and it needs
Pierogi Availability to do so. Its models are done; `uv run dbt build` fails because it doesn't know where
Pierogi Availability is.

1. **Declare the output port.** In `models/sources.yml` (TODO 2.1), declare Pierogi Availability's public table
   as a source, with the freshness the contract promises. Read the producer's contract for where and how fresh,
   and its dbt YAML for the columns, never its SQL. Then `uv run dbt build` and `uv run dbt source freshness`.
2. **Check the freshness yourself.** A consumer can test the producer's contract too:
   ```sh
   uv run datacontract test ../pierogi-availability/contract/availability-v1.odcs.yaml
   ```
3. **See the plan:** `uv run dbt show -s cooking_plan`.

## Part 3 · An app on the output port (35 minutes)

In `availability-app/`. The restaurant managers open it at 7:00, Babcia Zosia at 15:00. `data.py` reads the table
through the contract and is done; you build the page in `app.py` (TODO 3.1 to 3.4).

```sh
uv run streamlit run app.py      # opens http://localhost:8501, and reloads when you save
```

1. The header, from the contract: name, purpose, owner, where to ask.
2. Is the data fresh, against the contract's promise? Try it with the late van from part 1.5.
3. One restaurant, today: what was delivered, sold, and what's left.
4. Babcia Zosia's 15:00 decision: which flavours are running low tonight?

Change the purpose in the contract and reload the page: the app follows the contract.

## Part 4 · A breaking change (35 minutes)

The head chefs ask for availability **in pierogi, not portions**. One portion is 10 pierogi.

1. **Bartek's quick fix.** In `pierogi-availability/`, multiply by 10 and keep the column names, "so nobody has to
   change anything":
   ```sh
   cp changes/availability_quick_fix.sql models/public/availability.sql
   uv run dbt build
   cd ../kitchen-plan && uv run dbt build && cd ../pierogi-availability
   ```
   The names and types didn't change, so the enforced contract lets it through. What catches it? What would the
   kitchen have cooked tomorrow? Undo it: `git checkout models/public/availability.sql` and `uv run dbt build`.
2. **Bartek renames the columns.** Copy `changes/availability_v2.sql` over `models/public/availability.sql`, rename
   the three `portions_…` columns to `pierogi_…` in the dbt YAML too, and build. Then build Kitchen Plan. Who
   stopped the change, and who found out? Undo it: `git checkout models/`, then `uv run dbt build` in both.
3. **Do it properly: v2 next to v1.**
   1. Add the model: `cp changes/availability_v2.sql models/public/`.
   2. Tell dbt there are two versions. In `models/public/availability.yml`, right under `- name: availability`:
      ```yaml
          latest_version: 1                # v1 stays the default until its readers have moved
          versions:
            - v: 1
              defined_in: availability     # v1's SQL stays in availability.sql
              config:
                alias: availability        # and v1 keeps its table name: readers see no change
              deprecation_date: TODO       # when v1 goes away: give readers time to move
            - v: 2                         # availability_v2.sql, table availability_v2
              columns:
                - include: all
                  exclude: [portions_delivered, portions_sold, portions_left]
                - name: pierogi_delivered
                  # TODO: data_type, not_null, and the test, in pierogi now
                - name: pierogi_sold
                - name: pierogi_left
      ```
      Then `uv run dbt build`: both tables are built and tested.
   3. v2's metadata: copy `contract/availability-v1.odcs.yaml` to `contract/availability-v2.odcs.yaml`, with version `2.0.0`,
      `physicalName: availability_v2`, a description in pierogi, and the freshness measured on
      `availability.updated_at` of the new table. In v1's contract, set `status: deprecated` and say when it
      retires. Lint and test both.
4. **The consumer moves, when it's ready.** In `kitchen-plan/`, `uv run dbt build` is still green: it reads v1.
   To move, add the `availability_v2` table to `models/sources.yml`, then
   `cp changes/recent_days_on_v2.sql models/private/recent_days.sql` and build. And the app: what would you
   change?
5. **Retire v1.** When can the Restaurants team drop it, and how do they know nobody reads it any more?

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

## Debrief

- What did dbt's enforced contract catch, and what did it miss? What did the tests add, and the contract?
- The Sky Tower: why did only the reconciliation see it? Which other products need the same kind of test?
- The rename in part 4.2: dbt built it, and Kitchen Plan found out. What would have stopped it before the merge?
- The contract holds metadata only. Who reads it, and where (the catalog)? What would you add to it?
- On Snowflake, what changes? Schemas and roles do the separation, `dbt build` runs in a job per product, the
  freshness is a data metric function, the app runs in Streamlit in Snowflake with the owner's rights.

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
