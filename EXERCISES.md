# Exercises

About an hour and a half, in pairs on one laptop. Do [the setup](README.md#before-you-start-10-minutes) first.
[The README](README.md) explains the ideas: what a data contract is here, the workspace, when the contract runs.

| Part | Folder | Time | You | You learn |
|---|---|---|---|---|
| [1 · The example: a data product and its contract](#part-1--the-example-a-data-product-and-its-contract-30-minutes) | `pierogi-availability/` | 30 min | follow along: the facilitator shows it, you run it too | what a contract is made of, and what each check catches |
| [2 · Build an app on its output port](#part-2--build-an-app-on-its-output-port-50-minutes) | `availability-app/` | 50 min | write `app.py` (TODO 2.1 to 2.4) | a Streamlit app that reads a product through its contract |

The `solution` branch has the app done: `git diff main solution -- availability-app` if you're stuck.

## Part 1 · The example: a data product and its contract (30 minutes)

In `pierogi-availability/`. Pierogi Availability is a finished example: built, tested, with its contract filled in.
There is nothing to write. The facilitator walks through it; run the same commands on your laptop and answer the
questions as you go.

1. **The tests.** Open `models/public/availability.yml` and the `tests/` folder, then build:
   `uv run dbt build`. Sort the checks into three kinds: the shape (the columns and their types, enforced by
   `contract: {enforced: true}`), one column at a time, and rules across columns or tables. Which one is which?
2. **The metadata.** Open `contract/availability-v1.odcs.yaml`. What does it say that dbt can't? Who would read it,
   and where? Then:
   ```sh
   uv run datacontract lint contract/availability-v1.odcs.yaml     # is it a valid contract?
   uv run datacontract test contract/availability-v1.odcs.yaml     # is the data as fresh as promised?
   ```
3. **Break the shape.** In `models/public/availability.sql`, cast `portions_left` to `::varchar` instead of
   `::integer` and build again. What stops, and when: before or after the table is built? Put it back.
4. **The van is late.** Make this morning's delivery disappear, then build and test again:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py late
   uv run dbt build
   uv run datacontract test contract/availability-v1.odcs.yaml
   ```
   dbt is green and the contract is red: why? Leave it late for now, you'll see it in the app.
5. **A restaurant opens at the Sky Tower.** IT added it to the kitchen and the cash registers, not yet to the menu:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py reset
   uv run ../mock-snowflake/mock_snowflake.py sky
   uv run dbt build
   ```
   Every column is valid and every restaurant is known, yet one test fails. Which one, and what did the product do
   with the Sky Tower's sales? Then `uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build`.

**What to take away**

- the three kinds of checks (the shape, a column, several tables), and where each lives in dbt
- what the contract adds to dbt (owner, uses, readers, the promise) and who reads it: the catalog
- what stopped the `::varchar` (before the build), why the late van turned only the contract red, and why only one
  test saw the Sky Tower

## Part 2 · Build an app on its output port (50 minutes)

In `availability-app/`. The restaurant managers open the app at 7:00, Babcia Zosia at 15:00 to decide on an evening
van. `data.py` reads the product's table through the contract (where it lives, which table) and is done; you build
the page in `app.py`. Every place to fill in says `TODO 2.<n>`.

```sh
uv run streamlit run app.py      # opens http://localhost:8501, and reloads when you save
```

1. **TODO 2.1 · The header, from the contract:** the product's name, its purpose, its owner, where to ask.
2. **TODO 2.2 · Is the data fresh?** When it last landed and how old it is, against the contract's freshness
   promise: green when it keeps it, red when it doesn't. Try it with the late van from part 1.4.
3. **TODO 2.3 · One restaurant, today:** pick a restaurant and show what was delivered, sold, and what's left.
4. **TODO 2.4 · Babcia Zosia's 15:00 decision:** which flavours are running low tonight?
5. **Stretch:** six weeks of sell-outs in this restaurant, by flavour.

Then change the purpose in the contract and reload the page: the app follows the contract.

**Done when**

- [ ] the page shows the product's name, purpose, owner and channel, read from the contract
- [ ] the freshness box is green, and red after `mock_snowflake.py late` and a `dbt build`
- [ ] one restaurant's flavours today, and the flavours running low at Babcia Zosia's threshold

## Debrief

- Which checks would you add to one of your own dbt models tomorrow: on the shape, a column, or across tables?
- The Sky Tower: why did only the reconciliation see it? Which of your products need the same kind of test?
- The contract holds metadata only. Who reads it, and where (the catalog)? What would you add to it?
- The app read the table through the contract, and showed the promise next to the data. What would a reader lose
  without it?
- On Snowflake, what changes? Schemas and roles do the separation, `dbt build` runs in a scheduled job, the
  freshness is a data metric function, the app runs in Streamlit in Snowflake with the owner's rights.
