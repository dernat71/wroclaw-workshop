# Exercises

Four parts, about two and a half hours, in pairs on one laptop. Do [the setup](README.md#before-you-start-10-minutes)
first. [The README](README.md) explains the ideas: what a data contract is here, the workspace, when the contract
runs.

| Part | Folder | Time | You work in | You learn |
|---|---|---|---|---|
| [1 · The producer writes its contract](#part-1--the-producer-writes-its-contract-45-minutes) | `pierogi-availability/` | 45 min | `models/public/availability.yml`, `contract/availability-v1.odcs.yaml` | the tests (shape, quality, integrity) in dbt, the metadata in the contract |
| [2 · The consumer reads through the contract](#part-2--the-consumer-reads-through-the-contract-20-minutes) | `kitchen-plan/` | 20 min | `models/sources.yml` | reading another product through its output port and its promise |
| [3 · An app on the output port](#part-3--an-app-on-the-output-port-35-minutes) | `availability-app/` | 35 min | `app.py` | a Streamlit app that follows the contract |
| [4 · A breaking change](#part-4--a-breaking-change-35-minutes) | both dbt projects | 35 min | the dbt YAML, `contract/` | what a contract stops, and v2 next to v1 |

## Where the TODOs are

Every place to fill in says `TODO <part>.<n>` in the code. In VS Code, search the workspace for `TODO 1.` to find
those of part 1 (Cmd/Ctrl + Shift + F).

| TODO | File | What |
|---|---|---|
| 1.1 | `pierogi-availability/models/public/availability.yml` | each column's type and `not_null` |
| 1.2 | `pierogi-availability/models/public/availability.yml` | three tests: flavours exist in Menu, under 200 portions, never negative |
| 1.3 | `pierogi-availability/models/public/availability.yml` | switch on dbt's contract enforcement |
| 1.4 to 1.9 | `pierogi-availability/contract/availability-v1.odcs.yaml` | owner, purpose and uses, readers, freshness promise, support, status |
| 2.1 | `kitchen-plan/models/sources.yml` | Pierogi Availability's output port as a source, with its freshness |
| 3.1 to 3.4 | `availability-app/app.py` | header, freshness, one restaurant today, running low |
| 4.1, 4.2 | in the YAML you paste in part 4 | v1's end date, v2's columns |

The `solution` branch has parts 1 to 3 done: `git diff main solution -- pierogi-availability` if you're stuck.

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
4. **The metadata, in the contract.** In `contract/availability-v1.odcs.yaml`, TODO 1.4 to 1.9: the owner, the purpose and intended uses, who may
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

**Done when**

- [ ] `uv run dbt build` is green with `contract: {enforced: true}` and the three tests of TODO 1.2
- [ ] you can say what stopped the `::varchar`, and which test saw the Sky Tower and why only that one
- [ ] `uv run datacontract lint contract/availability-v1.odcs.yaml` and `uv run datacontract test contract/availability-v1.odcs.yaml` are green, and the status is `active`
- [ ] you saw dbt green and the contract red with the late van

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

**Done when**

- [ ] `uv run dbt build` is green in `kitchen-plan/`
- [ ] `uv run dbt source freshness` passes, with the thresholds the producer's contract promises
- [ ] you can answer from the contract alone: where is the table, how fresh is it, who do you call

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

**Done when**

- [ ] the page shows the product's name, purpose, owner and channel, read from the contract
- [ ] the freshness box is green, and red after `mock_snowflake.py late` and a `dbt build`
- [ ] one restaurant's flavours today, and the flavours running low at Babcia Zosia's threshold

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
              deprecation_date: TODO       # TODO 4.1 · when v1 goes away: give readers time to move
            - v: 2                         # availability_v2.sql, table availability_v2
              columns:
                - include: all
                  exclude: [portions_delivered, portions_sold, portions_left]
                - name: pierogi_delivered
                  # TODO 4.2 · data_type, not_null, and the test, in pierogi now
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

**Done when**

- [ ] you can say what caught the quick fix, and who found out about the rename
- [ ] `uv run dbt build` builds `availability` (v1) and `availability_v2` side by side, all tests green
- [ ] both contracts lint and test green, v1's says `deprecated` and when it retires
- [ ] Kitchen Plan builds on v1, then on v2 once you moved it

## Debrief

- What did dbt's enforced contract catch, and what did it miss? What did the tests add, and the contract?
- The Sky Tower: why did only the reconciliation see it? Which other products need the same kind of test?
- The rename in part 4.2: dbt built it, and Kitchen Plan found out. What would have stopped it before the merge?
- The contract holds metadata only. Who reads it, and where (the catalog)? What would you add to it?
- On Snowflake, what changes? Schemas and roles do the separation, `dbt build` runs in a job per product, the
  freshness is a data metric function, the app runs in Streamlit in Snowflake with the owner's rights.
