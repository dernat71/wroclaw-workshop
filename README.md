# Wrocław workshop: data products, contracts and an app

A hands-on afternoon on three things: a **data contract** between a producer and a consumer, what happens when the
producer **breaks** it, and a **Streamlit app** on top of a product's output port.

It continues the story of the morning. Krasnal Pierogi runs six pierogi restaurants in Wrocław with one central
kitchen. The Restaurants team owns **Pierogi Availability**: the portions each restaurant received, sold and has
left, per flavour and day. Today you finish its contract, plug a second product onto it, build its app, and then
the head chefs ask for something that breaks everything.

You won't write SQL today: the models are done. You write a contract (YAML) and an app (Python).

## One source for the contract

The product's data contract, in the Open Data Contract Standard (ODCS), is the one place where its promise is
written: owner, purpose and uses, who may read it, columns and types, quality and integrity rules, freshness. dbt
follows it: `datacontract dbt sync` writes the columns, types and tests into the dbt YAML, and dbt enforces them at
every build. The dbt YAML is generated, so nothing is maintained twice; a check in CI fails if someone edits it by
hand.

The contract lives in `pierogi-availability/contract/`, one file per version of the output port, and it comes in
pieces: the main file (`availability-v1.odcs.yaml`) points to shared column definitions in `definitions/`, which
the tools put together when they read it.

This is the workflow the ODCS tooling recommends: import the contract once from the existing dbt project, then keep
the contract as the source and sync it into dbt.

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
uv run dbt build                          # the producer builds: 2 views, 1 table, 1 test, all green
cd ../kitchen-plan && uv sync             # the consumer installs (it won't build yet: that's part 2)
cd ../availability-app && uv sync         # the app installs
```

The first `uv run` in each folder installs its packages, which takes a minute. Work in pairs, on one laptop.

## Part 1 · The producer writes its contract (50 minutes)

In `pierogi-availability/`. The product works and its table is built. Its dbt YAML is documented like most dbt
models today (descriptions, a few `not_null` tests, no types), and nobody knows what it promises.

1. **Where the contract comes from.** `contract/availability-v1.odcs.yaml` was bootstrapped from the dbt project with
   `datacontract import dbt` (the command is at the top of the file). Test it: it is red.
   ```sh
   uv run datacontract test contract/availability-v1.odcs.yaml
   ```
   Why? What could the import know from dbt, and what couldn't it?
2. **Write the contract.** Fill in TODO 1 to 9: the owner, the purpose and intended uses, who may read it, the
   right types, two rules on columns, the definition of a flavour (TODO 6, in `contract/definitions/`), one more
   rule on the table, the freshness promise. The owner's card from module 2 has most of the answers. Check as you go:
   ```sh
   uv run datacontract lint contract/availability-v1.odcs.yaml      # is it a valid contract?
   uv run datacontract test contract/availability-v1.odcs.yaml      # does the data keep the promise?
   ```
3. **Hand it to dbt.** Write the contract's types and tests into the dbt YAML, then switch on enforcement:
   ```sh
   uv run datacontract dbt sync contract/availability-v1.odcs.yaml
   ```
   Look at what changed in `models/public/availability.yml` and `tests/`: the rules of the shared definitions are
   there too. Then, under the model's `config:`, add `contract: {enforced: true}` and build with `uv run dbt build`.
   Commit: `git add -A && git commit -m "contract v1"`.
4. **Break it on purpose.** In `models/public/availability.sql`, cast `portions_left` to `::varchar` instead of
   `::integer` and build again. What stops, and when? Put it back.
5. **The CI check.** Bartek fixes a description straight in the dbt YAML and commits it. Do the same, then run
   what CI would run on his merge request:
   ```sh
   uv run datacontract dbt sync contract/availability-v1.odcs.yaml
   git diff --exit-code
   ```
   The sync puts the contract's version back, so git sees a difference and the check fails. Where should Bartek
   have made the change? Undo it: `git reset --hard HEAD~1`.
6. **The van is late.** Make this morning's delivery disappear, rebuild, and test the contract again:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py late
   uv run dbt build
   uv run datacontract test contract/availability-v1.odcs.yaml
   uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build     # back to normal
   ```
7. **A restaurant opens at the Sky Tower.** IT adds it to the kitchen and the cash registers, not yet to the menu:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py sky
   uv run dbt build
   uv run datacontract test contract/availability-v1.odcs.yaml
   ```
   The shape is right and every column is valid, yet one check fails. Which one, and what did the product do with
   the Sky Tower's sales? Then `uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build`.

## Part 2 · The consumer reads through the contract (20 minutes)

In `kitchen-plan/`. The Kitchen team plans tomorrow's cooking from the last four same weekdays, and it needs
Pierogi Availability to do so. Its models are done; `uv run dbt build` fails because it doesn't know where
Pierogi Availability is.

1. **Declare the output port.** In `models/sources.yml` (TODO 2.1), declare Pierogi Availability's public table
   as a source, with the freshness the contract promises. Read the producer's contract for the answers, not its
   code or its dbt YAML. Then `uv run dbt build` and `uv run dbt source freshness`.
2. **Check the promise yourself.** A consumer can test the producer's contract too:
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
2. Is the data fresh, against the contract's promise? Try it with the late van from part 1.6.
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
   uv run datacontract test contract/availability-v1.odcs.yaml
   cd ../kitchen-plan && uv run dbt build && cd ../pierogi-availability
   ```
   Does dbt's enforced contract stop it? What does? What would the kitchen have cooked tomorrow? Then undo it:
   `git checkout models/public/availability.sql` and `uv run dbt build`.
2. **Do it properly: v2 next to v1.**
   1. Copy `contract/availability-v1.odcs.yaml` to `contract/availability-v2.odcs.yaml`: v2's contract, next to
      v1's, pointing to the same shared definitions. In v2: version `2.0.0`, `physicalName: availability_v2`, the
      three columns become `pierogi_delivered`, `pierogi_sold` and `pierogi_left` (and the 200 rule becomes 2000).
   2. Ask the tool what this does to readers:
      `uv run datacontract breaking contract/availability-v1.odcs.yaml contract/availability-v2.odcs.yaml`
   3. Add the model: `cp changes/availability_v2.sql models/public/`.
   4. Tell dbt there are two versions. In `models/public/availability.yml`, right under `- name: availability`:
      ```yaml
          latest_version: 1                # v1 stays the default until its readers have moved
          versions:
            - v: 1
              defined_in: availability     # v1's SQL stays in availability.sql
              config:
                alias: availability        # and v1 keeps its table name: readers see no change
              deprecation_date: TODO       # when v1 goes away: give readers time to move
            - v: 2                         # availability_v2.sql, table availability_v2
      ```
   5. Sync v2's contract into dbt, then build and test both versions:
      ```sh
      uv run datacontract dbt sync contract/availability-v2.odcs.yaml
      uv run dbt build
      uv run datacontract test contract/availability-v1.odcs.yaml
      uv run datacontract test contract/availability-v2.odcs.yaml
      ```
      The sync points `latest_version` at 2: put it back to 1 (dbt's advice: v1 stays the default until its
      readers have moved). The tool knows which dbt version a contract is for from the `v1`/`v2` in its file name.
   6. In v1's contract, set `status: deprecated`.
3. **The consumer moves, when it's ready.** In `kitchen-plan/`, `uv run dbt build` is still green: it reads v1.
   To move, add the `availability_v2` table to `models/sources.yml`, then
   `cp changes/recent_days_on_v2.sql models/private/recent_days.sql` and build. And the app: what would you
   change?
4. **Retire v1.** When can the Restaurants team drop it, and how do they know nobody reads it any more?

## When does the contract run?

On the platform, dbt runs inside Snowflake (a dbt project in Snowflake, scheduled with a task); the data contract
CLI doesn't. It doesn't have to: the contract is turned into dbt at design time, and what dbt can't carry is
checked by Snowflake itself.

| When | What runs | Where | What it catches |
|---|---|---|---|
| A change is proposed (merge request) | `datacontract lint`, `datacontract breaking` (old against new contract), `datacontract dbt sync` then `git diff --exit-code`, `dbt build` on a test environment | CI (the repository's pipeline): the CLI only needs the files | an invalid contract, an unannounced breaking change, a hand-edited dbt YAML |
| Every build | `dbt build`: the enforced contract before the table is built, the contract's tests after | Snowflake, in the dbt project's scheduled run | a wrong shape, broken quality and integrity rules |
| Between builds | the freshness promise (and volumes) on the output port | Snowflake data metric functions (`FRESHNESS` with an expectation, on a schedule, with an alert), or `datacontract test` from a scheduled CI job | late or missing data: the service level |
| On the reader's side | `dbt source freshness`, the reader's own tests | the consumer's dbt run | the promise, as the reader sees it |
| Retirement | `status: deprecated`, the `deprecation_date`, who still reads it | the contract, dbt, Snowflake's access history | readers left behind |

Two details: `datacontract dbt sync` doesn't turn the freshness promise into a dbt test, which is why it needs its
own check between builds. And `dbt build` tests a table after building it: to keep bad data from readers, build and
test in the private schema, and publish to the public one only when the tests are green.

## Debrief

- What did dbt's enforced contract catch, and what did it miss? What did the ODCS contract add?
- The Sky Tower: why did only the integrity check see it? Which other products need the same check?
- The contract is the source and the dbt YAML is generated. What does that cost the developer, and what does it buy
  the reader? dbt's own answer (model contracts, versions, access) covers part of it: which part?
- Which parts of a contract would you share between products, like `definitions/restaurant_id.yaml`?
- The quick fix kept the names and types. Which line of the contract would have made the head chefs' request
  visible as a breaking change?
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
| | `uv run datacontract test contract/availability-v1.odcs.yaml` | does the data keep the contract? |
| | `uv run datacontract dbt sync contract/availability-v1.odcs.yaml` | write the contract's types and tests into dbt |
| | `uv run datacontract import dbt --source target/manifest.json --model <m>` | bootstrap a contract from a dbt model |
| | `uv run datacontract breaking <old> <new>` | what does a change do to readers? |
| app | `uv run streamlit run app.py` | run the app on http://localhost:8501 |
