# Wrocław workshop: data products, contracts and an app

A hands-on afternoon on three things: a **data contract** between a producer and a consumer, what happens when the
producer **breaks** it, and a **Streamlit app** on top of a product's output port.

It continues the story of the morning. Krasnal Pierogi runs six pierogi restaurants in Wrocław with one central
kitchen. The Restaurants team owns **Pierogi Availability**: the portions each restaurant received, sold and has
left, per flavour and day. Today you finish its contract, plug a second product onto it, build its app, and then
the head chefs ask for something that breaks everything.

You won't write SQL today: the models are done. You write dbt configuration (YAML), a contract (YAML) and an app
(Python).

## A contract in two halves, written once

| | Where | What | Checked by |
|---|---|---|---|
| The technical contract | dbt: `models/public/availability.yml` | columns, types, constraints, tests | `dbt build`, at every build; breaking changes against the last release |
| The promise around it | `datacontract.yaml` (ODCS) | owner, purpose and uses, who may read it, freshness, support | `datacontract test` (the freshness), the catalog for the rest |

Nothing is written twice. dbt is where the columns and tests already live in this team, so they stay there; the
contract adds what dbt can't say, and points to dbt for the columns.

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
| `pierogi_availability_public` | `pierogi-availability`: the output port, `availability_v1` | Kitchen Plan, the app |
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
uv run dbt build                          # the producer builds: 2 views, 1 table, 1 test, all green
cd ../kitchen-plan && uv sync             # the consumer installs (it won't build yet: that's part 2)
cd ../availability-app && uv sync         # the app installs
```

The first `uv run` in each folder installs its packages, which takes a minute. Work in pairs, on one laptop.

## Part 1 · The producer writes its contract (40 minutes)

In `pierogi-availability/`. The product works and its table is built, but it promises nothing.

1. **The technical contract, in dbt.** In `models/public/availability.yml`: the type and `not_null` constraint of
   each column (TODO 1.1), three tests (TODO 1.2), then switch on enforcement (TODO 1.3). Build after each step:
   `uv run dbt build`.
2. **Break it on purpose.** In `models/public/availability_v1.sql`, cast `portions_left` to `::varchar` instead of
   `::integer` and build again. What stops, and when? Put it back.
3. **The promise around it, in the contract.** In `datacontract.yaml`, TODO 1 to 6: the owner, the purpose and
   intended uses, who may read it, the freshness promise, where to ask. The owner's card from module 2 has most of
   the answers. Then:
   ```sh
   uv run datacontract lint      # is it a valid contract?
   uv run datacontract test      # does the data keep the promise? (the freshness, against the table)
   ```
4. **The van is late.** Make this morning's delivery disappear, rebuild, and test the contract again:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py late
   uv run dbt build
   uv run datacontract test
   uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build     # back to normal
   ```
   dbt is green and the contract is red: the data is valid, it's just not the data the readers were promised.

## Part 2 · The consumer reads through the contract (20 minutes)

In `kitchen-plan/`. The Kitchen team plans tomorrow's cooking from the last four same weekdays, and it needs
Pierogi Availability to do so. Its models are done; `uv run dbt build` fails because it doesn't know where
Pierogi Availability is.

1. **Declare the output port.** In `models/sources.yml` (TODO 2.1), declare Pierogi Availability's table as a
   source, with the freshness the contract promises. Read the producer's `datacontract.yaml` for where and how
   fresh, and its dbt YAML for the columns, never its SQL. Then `uv run dbt build` and
   `uv run dbt source freshness`.
2. **See the plan:** `uv run dbt show -s cooking_plan`.

## Part 3 · An app on the output port (35 minutes)

In `availability-app/`. The restaurant managers open it at 7:00, Babcia Zosia at 15:00. `data.py` reads the table
through the contract and is done; you build the page in `app.py` (TODO 3.1 to 3.4).

```sh
uv run streamlit run app.py      # opens http://localhost:8501, and reloads when you save
```

1. The header, from the contract: name, purpose, owner, where to ask.
2. Is the data fresh, against the contract's promise? Try it with the late van from part 1.4.
3. One restaurant, today: what was delivered, sold, and what's left.
4. Babcia Zosia's 15:00 decision: which flavours are running low tonight?

Change the purpose in the contract and reload the page: the app follows the contract.

## Part 4 · A breaking change (35 minutes)

The head chefs ask for availability **in pierogi, not portions**. One portion is 10 pierogi.

0. **Record what readers rely on today.** In `pierogi-availability/`:
   `uv run dbt parse --target-path published`. On the platform, this is the manifest of the last release, kept
   by CI; every change is compared with it.
1. **Bartek's quick fix.** Multiply by 10 and keep the column names, "so nobody has to change anything":
   ```sh
   cp changes/availability_quick_fix.sql models/public/availability_v1.sql
   uv run dbt build -s state:modified+ --state published
   cd ../kitchen-plan && uv run dbt build && cd ../pierogi-availability
   ```
   The names and types didn't change, so the enforced contract lets it through. What catches it? What would the
   kitchen have cooked tomorrow? Undo it: `git checkout models/public/availability_v1.sql`.
2. **Bartek renames the columns.** Copy `changes/availability_v2.sql` over `models/public/availability_v1.sql`,
   rename the three `portions_…` columns to `pierogi_…` in the YAML too, and run
   `uv run dbt build -s state:modified+ --state published`. What does dbt say? Undo it:
   `git checkout models/`.
3. **Do it properly: v2 next to v1.**
   1. Add the model: `cp changes/availability_v2.sql models/public/`.
   2. Declare version 2 in `models/public/availability.yml`, and give v1 its end date:
      ```yaml
          versions:
            - v: 1
              deprecation_date: TODO     # when v1 goes away: give readers time to move
            - v: 2                       # table availability_v2, from availability_v2.sql
              columns:
                - include: all
                  exclude: [portions_delivered, portions_sold, portions_left]
                - name: pierogi_delivered
                  # TODO: data_type, not_null, and the test, in pierogi now
                - name: pierogi_sold
                - name: pierogi_left
      ```
      Keep `latest_version: 1`: v1 stays the default until its readers have moved.
   3. `uv run dbt build -s state:modified+ --state published`: adding a version breaks nobody.
   4. In `datacontract.yaml`: version `2.0.0`, a second table `availability_v2` under `schema:` (in pierogi), its
      own freshness promise, and v1's description says when it retires. Then `uv run datacontract lint` and
      `uv run datacontract test`.
4. **The consumer moves, when it's ready.** In `kitchen-plan/`, `uv run dbt build` is still green: it reads v1.
   To move, add the `availability_v2` table to `models/sources.yml`, then
   `cp changes/recent_days_on_v2.sql models/private/recent_days.sql` and build. And the app: what would you
   change?
5. **Retire v1.** When can the Restaurants team drop it, and how do they know nobody reads it any more?

## Debrief

- What did dbt catch, and when: a wrong type, a renamed column, the quick fix? What did nothing catch but a test?
- What does `datacontract.yaml` add that dbt can't say? Where would readers find it on the platform?
- The contract was red while dbt was green (the late van). Whose problem is that, and who hears about it first?
- On Snowflake, what changes? Schemas and roles do the separation, the CI job keeps the last release's manifest,
  the app runs in Streamlit in Snowflake with the owner's rights.

## When something goes wrong

- **`Could not set lock on file`**: two programs write to `krasnal.duckdb` at once. Wait for the other command to
  finish. The app opens the file for a split second per query, so a retry works.
- **The data looks old**, or today is empty: `uv run mock_snowflake.py reset` in `mock-snowflake/`, then
  `uv run dbt build` in each dbt project.
- **dbt doesn't see a file you just added or renamed**: `uv run dbt build --no-partial-parse`.
- **Lost?** The `solution` branch has parts 1 to 3 done: `git diff main solution -- pierogi-availability`.

## Commands

| Where | Command | What it does |
|---|---|---|
| `mock-snowflake` | `uv run mock_snowflake.py reset \| late \| status` | rebuild the sources, make the van late, show what's in the database |
| dbt projects | `uv run dbt build` | build the models and run the tests |
| | `uv run dbt show -s <model>` | look at a model's rows |
| | `uv run dbt source freshness` | check the sources' freshness |
| producer | `uv run dbt parse --target-path published` | record the current release |
| | `uv run dbt build -s state:modified+ --state published` | build what changed since, and check for breaking changes |
| | `uv run datacontract lint` | is `datacontract.yaml` valid ODCS? |
| | `uv run datacontract test` | does the data keep the promise (freshness)? |
| app | `uv run streamlit run app.py` | run the app on http://localhost:8501 |
