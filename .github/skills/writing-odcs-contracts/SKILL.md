---
name: writing-odcs-contracts
description: Writes the ODCS (Open Data Contract Standard v3.2) data contract of a dbt data product's output port, from the product's code and notes, then validates it with datacontract-cli. Use it whenever someone asks to write, draft, document, review or update a data contract, an ODCS file or a `*.odcs.yaml` for a dbt project or data product, even if they only say "document this product" or "who owns this table". Not for writing dbt tests, dbt column YAML or SQL models.
---

# Writing an ODCS data contract

In this workspace a data contract has two halves. The **tests** (columns, types, constraints, quality, freshness and
integrity checks) live in dbt and run at every build. The **metadata** lives in the ODCS file this skill writes: what the
product is, who owns it, who may read it, where it lives, how fresh it is, where to ask. The platform publishes it to
the catalog. Never copy columns or tests into the contract: point to the dbt YAML instead.

The contract is a promise people will rely on. **Never invent** an owner, a reader, an approver, a service level or
a channel. Every value comes from evidence in the project or from the user; anything else is a question. And the
user decides: **show the draft and write the file only after their OK**.

## Workflow

Copy this checklist and tick it off:

```
- [ ] 1. Find the output port
- [ ] 2. Gather the evidence
- [ ] 3. Ask what's missing
- [ ] 4. Show the draft, wait for the OK
- [ ] 5. Write the contract
- [ ] 6. Validate, fix, repeat
- [ ] 7. Report
```

**1. Find the output port.** In the product's folder:
- `dbt_project.yml`: the project name, and which models folder is public (`+schema: public` gives the schema
  `<product>_public` through `macros/generate_schema_name.sql`).
- `models/public/*.sql`: one contract per public model (one output port). Its table name is the file name, unless a
  config sets an `alias`.
- `profiles.yml`: the server (type, database or file path, schema).

**2. Gather the evidence.** Read everything that says what the product is for: `README.md`, `docs/`, chat exports,
orchestration or schedule files, comments in the SQL, `models/sources.yml` (what it reads), and `git log` (who
works on it). For each value you will write, note where it comes from.

**3. Ask what's missing.** List the questions for the owner in one message, each with what you found and what you
propose, and stop: wait for the answers before going on. Typically: who approves a new reader, the reader role's name, who covers support
when the usual person is away, the service level if no time is stated, the meaning of cryptic columns. If the user
can't answer, write the field with `TODO:` in its value and list it in the report: never guess.

**4. Show the draft, wait for the OK.** With the answers in, show the user the contract you are about to write: the
values, each with where it comes from, and the `TODO:` left. Stop, and write nothing until they say it's right. If
they change something, show it again.

**5. Write the contract** at `<product>/contract/<table>-v1.odcs.yaml`, starting from
[assets/contract-template.odcs.yaml](assets/contract-template.odcs.yaml). Read
[references/odcs-fields.md](references/odcs-fields.md) for what each field should say. For a finished example in
this workspace, see `pierogi-availability/contract/availability-v1.odcs.yaml`.

**6. Validate, fix, repeat**, from the product's folder:
```sh
uv run datacontract lint contract/<table>-v1.odcs.yaml        # valid ODCS?
```
Fix every lint error and run it again until it passes. The contract only states the promises; the tests that keep
them are dbt's. If a promise has no test (a freshness promise and no freshness test in the dbt YAML), say so in the
report: don't write the test unless asked.

**7. Report** in a few lines: the file written, where each part came from, the open `TODO:` values, and what the
product lacks beyond the contract (for instance no dbt YAML documenting the columns, or no tests).

## Gotchas

- `dataProduct` is deprecated since ODCS v3.1: leave it out.
- `team` is an object (`name`, `members`), not a list. Each member needs a `username`.
- `slaProperties` freshness needs `element: <table>.<timestamp column>`: the column a dbt freshness test checks.
- Paths in `authoritativeDefinitions` are relative to the contract file: `../models/public/<table>.yml`.
- `servers[].database` is relative to the folder you run the command from: run `datacontract` from the product's
  folder.
- `status: draft` until the owner has confirmed the contract, then `active`: their OK in step 4 is that confirmation.
