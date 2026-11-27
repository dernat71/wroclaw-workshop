# Wrocław workshop: agentic coding, data contracts, and an app on top

A hands-on session on three things: working with a **coding agent** and its skills, what a **data contract** looks
like on a real data product (and a skill that writes one), and a **Streamlit app** built on a product's output port.

It continues the story of the morning. Krasnal Pierogi runs six pierogi restaurants in Wrocław with one central
kitchen. The Restaurants team owns **Pierogi Availability**: the portions each restaurant received, sold and has
left, per flavour and day. The product is built and has its contract: you look at it and see what its checks catch.
Then you teach your agent to write the contract of the Kitchen team's **Demand Forecast**, which nobody has
documented, and build the app the restaurant managers will open every morning.

You won't write SQL today. You read dbt and a contract (YAML), write a skill (Markdown) and an app (Python).

**What to do, step by step: [EXERCISES.md](EXERCISES.md).** This README explains the ideas and the setup.

## What a data contract is, here

A data product's contract is the sum of two things, each written once:

| | What it says | Where it lives | What it's for |
|---|---|---|---|
| **The metadata** | what the product is: purpose and uses, the people who own it, who may read it (roles), where it lives (the schema), the service level (freshness), support | `contract/availability-v1.odcs.yaml`, in the Open Data Contract Standard (ODCS) | it is moved to and shown in the catalog (Atlan), so readers know what they can rely on |
| **The tests** | that what you expose is right: the shape (columns and types), the quality of each column (freshness included), and the rules that span several columns or tables (integrity) | dbt: `models/public/availability.yml` for the shape and the column tests, `tests/` for the rules across tables | they run at every build, before readers see the data: you don't break other people's things, and you stay aligned with what you promised |

The metadata is the promise, the tests keep it. Nothing is written twice: the team already works in dbt, so the
tests stay there, and the contract points to the dbt YAML for the columns.

## The workspace

```
wroclaw-workshop/
├── .github/skills/          the agent skills (Copilot; linked from .claude/skills and .agents/skills)   you write one
├── mock-snowflake/          the "Snowflake database": one DuckDB file, and the IT team's loads
├── pierogi-availability/    a data product with its tests and contract, Restaurants team         the example
├── demand-forecast/         a data product nobody documented, Kitchen team                       your skill documents it
├── availability-app/        Streamlit, Restaurants team: reads Pierogi Availability's output port   you build it
└── talk-with-your-data/     in Snowflake: a semantic view on Pierogi Availability, and an agent on it  you run it
```

Every folder is an independent project, with its own `pyproject.toml`, its own virtual environment and its own
commands: run them from inside the folder. Nothing is shared but the database, exactly like products on the
platform. The exception is `talk-with-your-data/`: SQL you run in a real Snowflake account, where semantic views and
agents live.

The database follows the platform's layout: one database, a **pair of schemas per product**.

| Schema | Written by | Read by |
|---|---|---|
| `menu_public`, `kitchen_batches_public`, `sales_public` | IT (`mock_snowflake.py`), the source-aligned products | Pierogi Availability |
| `pierogi_availability_private` | `pierogi-availability`: what dbt builds on the way | nobody else |
| `pierogi_availability_public` | `pierogi-availability`: the output port, under the contract | the app, and any other reader |
| `demand_forecast_private`, `demand_forecast_public` | `demand-forecast` | the kitchen's night shift |

On Snowflake the same split is enforced by roles: a reader gets the reader role of `PIEROGI_AVAILABILITY_PUBLIC`,
never its writer. Here it is a rule you keep yourself.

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
uv run dbt build                          # the product builds: 2 views, 1 table, its tests, all green
cd ../demand-forecast && uv run dbt build # the undocumented one builds too
cd ../availability-app && uv sync         # the app installs
```

The first `uv run` in each folder installs its packages, which takes a minute. Work in pairs, on one laptop, with
a coding agent in VS Code: GitHub Copilot in agent mode, Claude Code or Codex. On Windows, clone with symlinks on
(`git clone -c core.symlinks=true ...`) if you use Claude Code or Codex, so they find the skills.

## The exercise

**[EXERCISES.md](EXERCISES.md)**: the four parts, step by step: agentic coding, data contracts (the example, then
a skill that writes a contract), Streamlit, and talking with your data through a Snowflake semantic view.

## When does the contract run?

On the platform, dbt runs inside Snowflake (a dbt project in Snowflake, scheduled with a task). The tests run with
it, the freshness test included; the metadata is published. Nothing else runs the contract.

| When | What runs | Where | What it catches |
|---|---|---|---|
| A change is proposed (merge request) | `dbt build` on a test environment, `datacontract lint` | CI (the repository's pipeline) | a wrong shape, broken tests, an invalid contract |
| The change is merged | the contract is published to the catalog | the platform (to Atlan) | readers see the owner, the uses, the promise |
| Every build | `dbt build`: the enforced contract before the table is built, the quality, freshness and integrity tests after | Snowflake, in the dbt project's scheduled run | a wrong shape, broken quality and integrity rules, late data |
| A build doesn't run | the scheduled job's failure alert | Snowflake, on the task that runs dbt | no build, so no test: a stopped schedule |

One detail: `dbt build` tests a table after building it. To keep bad data from readers, build and test in the
private schema, and publish to the public one only when the tests are green.

## When something goes wrong

- **`Could not set lock on file`**: two programs write to `krasnal.duckdb` at once. Wait for the other command to
  finish. The app opens the file for a split second per query, so a retry works.
- **The data looks old**, or today is empty: `uv run mock_snowflake.py reset` in `mock-snowflake/`, then
  `uv run dbt build` in `pierogi-availability/` and `demand-forecast/`.
- **Lost?** The `solution` branch has the skill, the contract it writes and the app: `git diff main solution`.

## Commands

| Where | Command | What it does |
|---|---|---|
| `mock-snowflake` | `uv run mock_snowflake.py reset \| late \| sky \| status` | rebuild the sources, make the van late, open the Sky Tower, show what's in the database |
| | `uv run mock_snowflake.py export` | facilitator: write the Snowflake data load of part 4 |
| `pierogi-availability` | `uv run dbt build` | build the models, enforce the contract, run the tests |
| | `uv run dbt show -s availability` | look at the output port's rows |
| | `uv run datacontract lint contract/availability-v1.odcs.yaml` | is the contract valid ODCS? |
| `demand-forecast` | `uv run dbt build` | build the forecast |
| | `uv run datacontract lint contract/<file>.odcs.yaml` | is the contract your skill wrote valid ODCS? |
| `availability-app` | `uv run streamlit run app.py` | run the app on http://localhost:8501 |
