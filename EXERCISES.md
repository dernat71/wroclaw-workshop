# Exercises

The module has three parts, in pairs on one laptop. Do [the setup](README.md#before-you-start-10-minutes) first.
[The README](README.md) explains the ideas: what a data contract is here, the workspace, when the contract runs.

| Part | Folder | Time | You | You learn |
|---|---|---|---|---|
| 1 · Agentic coding: skills and workflow | (the talk) | 20 min | listen, try along | how a coding agent works in a repo, and what a skill is |
| [2 · Data contracts](#part-2--data-contracts-70-minutes) | `pierogi-availability/`, `demand-forecast/`, `.github/skills/` | 70 min | follow the example, then write a skill | what a contract is made of, and how to make an agent write one well |
| [3 · Streamlit](#part-3--streamlit-50-minutes) | `availability-app/` | 50 min | write `app.py` (TODO 3.1 to 3.4) | a Streamlit app that reads a product through its contract |

You need a coding agent in VS Code: GitHub Copilot in agent mode, Claude Code or Codex. The `solution` branch has
the skill, the contract it writes and the app: `git diff main solution` if you're stuck.

## Part 1 · Agentic coding: skills and workflow

The talk. Nothing to do in the repo, except opening it in VS Code with your agent ready for part 2.

## Part 2 · Data contracts (70 minutes)

### The example: a data product and its contract (20 minutes)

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
   dbt is green and the contract is red: why? Then `uv run ../mock-snowflake/mock_snowflake.py reset`.
5. **A restaurant opens at the Sky Tower.** IT added it to the kitchen and the cash registers, not yet to the menu:
   ```sh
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

### Exercise: a skill that writes the contract of an undocumented product (50 minutes)

`demand-forecast/` is the Kitchen team's forecast: it works, the night shift uses it every morning, and nothing about
it is written down. No contract, no column descriptions, a two-line README. What people know about it is scattered:
a Teams thread in `docs/`, a job schedule in `orchestration/`, comments in the SQL.

Your job: write an **agent skill** that writes the ODCS contract of a product like this one, following the best
practices for ODCS, and run it. A skill is a folder with a `SKILL.md`: instructions your agent loads when the task
matches, with reference files and templates next to it ([the format](https://agentskills.io/specification)). Skills
go in `.github/skills/<skill-name>/`, where Copilot looks; Claude Code and Codex find them through
`.claude/skills` and `.agents/skills`, which point there ([.github/skills/README.md](.github/skills/README.md)).

1. **Look at the target (5 min).** Build it (`uv run dbt build` in `demand-forecast/`) and skim its files. What
   could a contract say from what's here? What's missing, that only a person knows?
2. **Try without a skill (5 min).** In a new chat, ask your agent: *"Write the data contract for the
   demand-forecast product."* Look at what it writes, then move it aside:
   rename `demand-forecast/contract/` to `demand-forecast/contract-without-skill/`. What did it invent?
3. **Find the best practices (10 min).** Ask your agent to research how to write a good ODCS v3.2 contract, from
   the standard ([bitol-io.github.io/open-data-contract-standard](https://bitol-io.github.io/open-data-contract-standard/latest/))
   and current practice (the datacontract.com docs, Martin Fowler's *Data Contracts* article, Entropy Data), and
   to sum it up field by field, with its sources. This becomes your skill's reference file. Remember the choice of
   this workspace: the contract holds the metadata, the columns and tests stay in dbt.
4. **Write the skill (15 min)** in `.github/skills/writing-odcs-contracts/`, with your agent's help:
   - `SKILL.md`: a front matter with `name` (the folder's name) and a `description` that says what the skill does
     and when to use it, with the words people will type ("data contract", "ODCS", "document this product"). Then
     a short workflow the agent ticks off: find the output port, gather the evidence, ask what's missing, write,
     validate, report.
   - `references/`: the best practices from step 3. `assets/`: a contract template, built from Pierogi
     Availability's.
   - Two rules that matter most: **never invent** an owner, a reader, an approver or a service level (ask, or write
     `TODO:`), and **validate**: run `datacontract lint` and `datacontract test`, fix, run again.
   - Keep `SKILL.md` short (well under 500 lines): it's read every time the skill runs.
5. **Run it (10 min).** In a new chat, ask the same question as in step 2 (or call the skill by name: `/` in
   Copilot and Claude Code, `$` in Codex). When it asks the owner's questions, answer as Tomek (below). Check:
   ```sh
   uv run datacontract lint contract/<file>.odcs.yaml
   uv run datacontract test contract/<file>.odcs.yaml
   ```
6. **Compare (5 min).** With and without the skill: what changed? Then swap with the next pair: run their skill on
   your laptop. Does it trigger, does it ask, does it pass?

<details>
<summary>If the skill asks: Tomek's answers</summary>

- My email is tomek@krasnal.example.
- The reader role is `DEMAND_FORECAST_READER`, and I approve new readers.
- From 15 to 31 December, I answer in #kitchen-forecast myself, and the failure mail goes to me too.
- The forecast must be there by 3:45 every day: if it's more than a day old at 3:45, it's late.
- `qty_lo` and `qty_hi` are the lowest and highest sales of the same weekday in the last 4 weeks; `so_flag` means
  the flavour sold out on at least one of those days.

</details>

**Done when**

- [ ] `.github/skills/writing-odcs-contracts/SKILL.md` has a valid front matter, and a new chat finds the skill
- [ ] the skill wrote `demand-forecast/contract/<table>-v1.odcs.yaml`, and `datacontract lint` and
  `datacontract test` are green
- [ ] every value comes from the project or from Tomek's answers, and anything still unknown says `TODO:`
- [ ] you can say what the skill changed compared with the agent alone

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

## Debrief

- The Sky Tower: why did only the reconciliation see it? Which of your products need the same kind of test?
- The contract holds metadata only. Who reads it, and where (the catalog)? What would you add to it?
- Your skill: what did it change, compared with the agent alone? Which of your team's habits would you write down
  as a skill next?
- An agent wrote a contract from a chat export and a schedule. Which of your products could get one this way, and
  who must confirm it before it says `active`?
- The app read the table through the contract, and showed the promise next to the data. What would a reader lose
  without it?
