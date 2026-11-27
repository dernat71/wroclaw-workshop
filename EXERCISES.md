# Exercises

The module has four parts, in pairs on one laptop. Do [the setup](README.md#before-you-start-10-minutes) first.
[The README](README.md) explains the ideas: what a data contract is here, the workspace, when the contract runs.

| Part | Folder | Time | You | You learn |
|---|---|---|---|---|
| 1 · Agentic coding: skills and workflow | (the talk) | 20 min | listen, try along | how a coding agent works in a repo, and what a skill is |
| [2 · Data contracts](#part-2--data-contracts-70-minutes) | `pierogi-availability/`, `demand-forecast/`, `.github/skills/` | 70 min | run the example, then write a skill | what a contract is made of, and how to make an agent write one well |
| [3 · Streamlit](#part-3--streamlit-50-minutes) | `availability-app/` | 50 min | write `app.py` (TODO 3.1 to 3.4) | a Streamlit app that reads a product through its contract |
| [4 · Talk with your data](#part-4--talk-with-your-data-30-minutes) | `talk-with-your-data/`, in Snowflake | 30 min | build a semantic view and an agent on it | how a semantic view defines the business words once, for people and agents |

You need a coding agent in VS Code: GitHub Copilot in agent mode, Claude Code or Codex. The `solution` branch has
the skill, the contract it writes and the app: `git diff main solution` if you're stuck.

## Part 1 · Agentic coding: skills and workflow

The talk. Nothing to do in the repo, except opening it in VS Code with your agent ready for part 2.

## Part 2 · Data contracts (70 minutes)

### Exercise: run the example (20 minutes)

In `pierogi-availability/`, in pairs, on your own. Pierogi Availability is a finished example: built, tested, with
its contract filled in. There is nothing to write: run the commands, break things on purpose, and answer the
questions as you go. The answers are folded at the end; open them once you've tried.

Start from fresh data: the freshness test fails on data more than 12 hours old, so data loaded yesterday would turn
step 1 red.

```sh
cd pierogi-availability
uv run ../mock-snowflake/mock_snowflake.py reset
```

1. **The tests.** Open `models/public/availability.yml` and the `tests/` folder, then build:
   `uv run dbt build`. Sort the checks into three kinds: the shape (the columns and their types, enforced by
   `contract: {enforced: true}`), one column at a time (the freshness of `updated_at` included), and rules across
   columns or tables. Which one is which?
2. **The metadata.** Open `contract/availability-v1.odcs.yaml`. What does it say that dbt can't? Who would read it,
   and where? It promises data at most 12 hours old: which dbt test keeps that promise? Then check the file is
   valid ODCS:
   ```sh
   uv run datacontract lint contract/availability-v1.odcs.yaml
   ```
3. **Break the shape.** In `models/public/availability.sql`, near the end of the file, change the cast of
   `portions_left` from `::integer` to `::varchar`, then run `uv run dbt build` again. It stops before building the
   table: why? Put it back.
4. **The van is late.** The kitchen's van delivers every restaurant at 6:00, and IT loads the delivery by 6:20.
   `late` plays a morning where the van hasn't come: it deletes today's deliveries and today's sales from the
   sources, so the newest data left is from last night. Then build again:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py late
   uv run dbt build
   ```
   Every row is still valid, yet one test fails: `fresher_than`, the contract's 12-hour promise. Why do all the
   others pass? (Before about 9:20, last night's data is still under 12 hours old and the test passes too.)
   Then `uv run ../mock-snowflake/mock_snowflake.py reset`.
5. **A restaurant opens at the Sky Tower.** `sky` adds a seventh restaurant, Krasnal Sky Tower (`WRO-SKY`), open
   for a week: the kitchen delivers it and its cash registers sell, but IT hasn't added it to the menu's list of
   restaurants yet:
   ```sh
   uv run ../mock-snowflake/mock_snowflake.py sky
   uv run dbt build
   ```
   Every column is valid and every restaurant in the product is known, yet one test fails. Which one? See the
   restaurant it names with `uv run dbt show -s <the test's name>`: where did its sales go?
   Then `uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build`.

<details>
<summary>The answers</summary>

1. The shape: `contract: {enforced: true}` with the `data_type` of every column. One column at a time: the
   `not_null` constraints, `relationships` to Menu, `less_than` 200, `not_negative`, `fresher_than` 12 hours. Across
   tables: `one_row_per_restaurant_flavour_and_day` and `every_restaurant_that_sells_is_in_the_product`, in `tests/`.
2. The owner, the uses and what it's not for, the readers (the role and who approves it), where it lives, the
   promise (fresh by 6:45, at most 12 hours old), where to ask. `fresher_than` on `updated_at` keeps the promise.
3. dbt stops before it builds the table: the enforced contract compares the model's columns and types with the YAML
   and lists the mismatch (`portions_left`: VARCHAR in the model, INTEGER in the contract), and skips the tests.
   Readers never see the wrong type.
4. Every row is still correct, only old: the shape and the column rules look at what's there, and nothing is wrong
   with it. Only `fresher_than` looks at what's missing, through the age of the newest row.
5. `every_restaurant_that_sells_is_in_the_product` fails and names `WRO-SKY`. The model's inner join to Menu's
   restaurants dropped every Sky Tower row, without an error; `relationships` passes because the rows it would
   check are gone.

</details>

**What to take away**

- the three kinds of checks (the shape, a column, several tables), and where each lives in dbt
- what the contract adds to dbt (owner, uses, readers, the promise) and who reads it: the catalog; dbt keeps the
  promise
- why the `::varchar` stopped the build before the table was built, why only the freshness test saw the late van,
  and why only one test saw the Sky Tower

### Exercise: a skill that documents a data product (50 minutes)

`demand-forecast/` is the Kitchen team's forecast: it works, the night shift uses it every morning, and nothing about
it is written down. No contract, no column descriptions, a two-line README. What people know about it is scattered:
a Teams thread in `docs/`, a job schedule in `orchestration/`, comments in the SQL.

Your job: write an **agent skill** that documents a dbt product like this one as an ODCS contract, following the
best practices for ODCS, with you in the loop: it reads the project, asks you what the project doesn't say, shows
you the draft and writes it only after your OK. A skill is a folder with a `SKILL.md`: instructions your agent loads
when the task matches, with reference files and templates next to it ([the format](https://agentskills.io/specification)). Skills
go in `.github/skills/<skill-name>/`, where Copilot looks; Claude Code and Codex find them through
`.claude/skills` and `.agents/skills`, which point there ([.github/skills/README.md](.github/skills/README.md)).

1. **Look at the target (5 min).** Build it (`uv run dbt build` in `demand-forecast/`) and skim its files. What
   could a contract say from what's here? What's missing, that only a person knows?
2. **Find the best practices (10 min).** Ask your agent to research how to write a good ODCS v3.2 contract, from
   the standard ([bitol-io.github.io/open-data-contract-standard](https://bitol-io.github.io/open-data-contract-standard/latest/))
   and current practice (the datacontract.com docs, Martin Fowler's *Data Contracts* article, Entropy Data), and
   to sum it up field by field, with its sources. This becomes your skill's reference file. Remember the choice of
   this workspace: the contract holds the metadata, the columns and tests stay in dbt.
3. **Write the skill (20 min)** in `.github/skills/writing-odcs-contracts/`, with your agent's help:
   - `SKILL.md`: a front matter with `name` (the folder's name) and a `description` that says what the skill does
     and when to use it, with the words people will type ("data contract", "ODCS", "document this product"). Then
     a short workflow the agent ticks off: find the output port, gather the evidence, ask what's missing, show the
     draft and wait for your OK, write, validate, report.
   - `references/`: the best practices from step 2. `assets/`: a contract template, built from Pierogi
     Availability's.
   - Three rules that matter most: **ask, don't guess** an owner, a reader, an approver or a service level (ask, or
     write `TODO:`); **confirm**: show the draft and write the file only after your OK; and **validate**: run
     `datacontract lint`, fix, run again.
   - Keep `SKILL.md` short (well under 500 lines): it's read every time the skill runs.
4. **Run it (10 min).** In a new chat, ask your agent: *"Write the data contract for the demand-forecast product."*
   (or call the skill by name: `/` in Copilot and Claude Code, `$` in Codex). You play the owner: Krasnal is made
   up, so answer its questions as you like, or with Tomek's answers below. Check that it waited for your OK, then:
   ```sh
   uv run datacontract lint contract/<file>.odcs.yaml
   ```
5. **Swap (5 min).** Run the next pair's skill on your laptop. Does it trigger, does it ask, does it wait for your
   OK, does it pass?

<details>
<summary>If you'd rather not make them up: Tomek's answers</summary>

- My email is tomek@krasnal.example.
- The reader role is `DEMAND_FORECAST_READER`, and I approve new readers.
- From 15 to 31 December, I answer in #kitchen-forecast myself, and the failure mail goes to me too.
- The forecast must be there by 3:45 every day: if it's more than a day old at 3:45, it's late.
- `qty_lo` and `qty_hi` are the lowest and highest sales of the same weekday in the last 4 weeks; `so_flag` means
  the flavour sold out on at least one of those days.

</details>

**Done when**

- [ ] `.github/skills/writing-odcs-contracts/SKILL.md` has a valid front matter, and a new chat finds the skill
- [ ] the skill wrote `demand-forecast/contract/<table>-v1.odcs.yaml`, and `datacontract lint` is green
- [ ] it asked you what the project doesn't say, and showed you the draft before writing it
- [ ] every value comes from the project or from your answers, and anything still unknown says `TODO:`

## Part 3 · Streamlit (50 minutes)

In `availability-app/`. The restaurant managers open the app at 7:00, Babcia Zosia at 15:00 to decide on an evening
van. `data.py` reads Pierogi Availability's table through its contract (where it lives, which table) and is done;
you build the page in `app.py`. Every place to fill in says `TODO 3.<n>`.

```sh
uv run streamlit run app.py      # opens http://localhost:8501, and reloads when you save
```

1. **TODO 3.1 · The header, from the contract:** the product's name, its purpose, its owner, where to ask.
2. **TODO 3.2 · Is the data fresh?** When it last landed and how old it is, against the contract's freshness
   promise: green when it keeps it, red when it doesn't. Try it with the late van from part 2.
3. **TODO 3.3 · One restaurant, today:** pick a restaurant and show what was delivered, sold, and what's left.
4. **TODO 3.4 · Babcia Zosia's 15:00 decision:** which flavours are running low tonight?
5. **Stretch:** six weeks of sell-outs in this restaurant, by flavour. Or ask your agent to build it.

Then change the purpose in the contract and reload the page: the app follows the contract.

**Done when**

- [ ] the page shows the product's name, purpose, owner and channel, read from the contract
- [ ] the freshness box is green, and red after `mock_snowflake.py late` and a `dbt build`
- [ ] one restaurant's flavours today, and the flavours running low at Babcia Zosia's threshold

## Part 4 · Talk with your data (30 minutes)

In Snowflake, not on your laptop: semantic views and agents are Snowflake features. Log in to Snowsight with your
pair's user (the facilitator hands them out), with the role `WORKSHOP` and the warehouse `WORKSHOP_WH`. Your pair has
its own schema, `WORKSHOP.PAIR_<nn>`: in each file below, replace `PAIR_01` with yours before you run it.

Last week's sell-out rate was 5% for the kitchen, 29% for marketing and 93% for the restaurants: same data, three
definitions of "sold out" and of "last week". A semantic view writes the definition once, next to the data, and
everything that reads it, people, apps and agents, gets the same answer.

1. **Build the semantic view (7 min).** Open [talk-with-your-data/semantic_view.sql](talk-with-your-data/semantic_view.sql)
   in a Snowsight worksheet (paste it), replace `PAIR_01`, run it all. Read its five parts: tables, relationships,
   facts, dimensions, metrics. Where is "sold out" defined, and what is "a week"? The last query gives the sell-out
   rate by flavour for last week: note the numbers.
2. **Create your agent (3 min).** Same with [talk-with-your-data/agent.sql](talk-with-your-data/agent.sql): it creates
   an agent whose only tool is Cortex Analyst on your semantic view.
3. **Talk with your data (8 min).** Open your agent: Snowsight, AI & ML › Agents › `PIEROGI_AGENT`, or Snowflake
   CoWork (ai.snowflake.com). Ask, and for each answer open the SQL it ran:
   - *What was the sell-out rate by flavour last week?* Same numbers as step 1?
   - *How many pierogi did Krasnal Rynek sell yesterday?* Portions or pierogi?
   - *Which restaurant wastes the most?* Nobody defined "waste": where did the agent find it?
   - *What is our margin on ruskie?* What should it say?
4. **Stretch: give the kitchen its number (5 min).** The kitchen only counts a sell-out before 19:00. Add the two
   lines at the end of semantic_view.sql, run it again, then ask your agent for *the kitchen's sell-out rate last
   week*. One word, one meaning: the kitchen's number gets its own name.

<details>
<summary>The answers</summary>

1. "Sold out" is the `sold_out` fact (the last portion sold before closing) and the `sell_out_rate` metric averages
   it over flavour-days. The week is the `week` dimension (from Monday) and the `ai_sql_generation` instruction:
   a week runs Monday to Sunday, "last week" is the last full one.
2. The agent's tool is the semantic view, nothing else: it can't read other tables, and it doesn't make up a
   definition.
3. The same numbers: the agent wrote SQL on `sell_out_rate`, not its own. Pierogi: the `pierogi_sold` metric, one
   portion is 10 pierogi. "Waste" is a synonym of `leftover_rate`. Margin: not in the semantic view, so it says it
   can't answer; costs belong to another product.
4. `early_sell_out_rate`, close to the kitchen's 5%: a new metric with its own name, next to `sell_out_rate`, which
   still means what it meant.

</details>

**Done when**

- [ ] your semantic view runs, and its last query gives last week's sell-out rate by flavour
- [ ] your agent gives the same numbers, and you've read the SQL behind its answers
- [ ] it answered the pierogi and waste questions from the definitions, and declined the margin

## Debrief

- The Sky Tower: why did only the test across tables see it? Which of your products need the same kind of test?
- The contract holds metadata only. Who reads it, and where (the catalog)? What would you add to it?
- Your skill: what did it ask you, and what did it find on its own? Which of your team's habits would you write down
  as a skill next?
- An agent wrote a contract from a chat export and a schedule. Which of your products could get one this way, and
  who must confirm it before it says `active`?
- The app read the table through the contract, and showed the promise next to the data. What would a reader lose
  without it?
- Which word means three things in your reports today (net sales, margin, on time)? Where would its one definition
  live, and who owns it?
