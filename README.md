# Read model impact

An MCP server that tells the agent **which read models and BI reports break when a column changes**.

With CQRS, the write model feeds views made for screens and reports. The agent renames a column, all the tests of the service pass, and the executive dashboard is empty on Monday morning. The link between the column and the dashboard is not in the code: it is in the database.

## Start

```bash
./setup.sh                  # starts a PostgreSQL database with a write model, read models and reports and installs the server
.venv/bin/python demo.py    # plays the agent, scene by scene
```

You need Docker and Python 3.10 or later. Port used: `127.0.0.1:15432`. To stop and erase everything: `docker compose down -v`.

Then open this folder with Claude Code (`.mcp.json`) or VS Code (`.vscode/mcp.json`) and ask:

- *Which read models depend on `write_model.orders`?*
- *I want to rename `amount_cents`: what breaks, and whom should I warn?*
- *How is the daily revenue computed?*

Excerpt of `demo.py`:

```text
I want to rename amount_cents. What breaks?
  call     : column_impact({'table': 'write_model.orders', 'column': 'amount_cents'})
  {
    "column": "write_model.orders.amount_cents",
    "no_known_impact": false,
    "affected_read_models": [
      {
        "read_model": "read_model.daily_revenue",
        "certainty": "certain (reads the column)",
        "reports": [
          {
            "name": "Daily closing",
            "team": "finance",
            "critical": true
          }
        ]
      },
  [...]
  remember : The cascade is followed: a view reads another view, which feeds the dashboard.
```

## How it works

```mermaid
flowchart LR
  agent["Agent"] --> mcp["MCP server"] -->|"agent_ro account"| db[("PostgreSQL<br/>structure only")]
  ci["check_ci.py<br/>blocks the migration"] --> db
  orders["write_model.orders"] --> daily["daily_revenue"] --> monthly["monthly_revenue"] --> report["Executive dashboard"]
```

| Tool | Use |
| --- | --- |
| `list_read_models` | Every read view, what it is for and the BI reports built on it. |
| `column_impact` | Read models and reports affected if this column changes. Example: table='write_model.orders', column='status'. |
| `read_definition` | The SQL query that defines a read model. Gives the structure, never the data. |

Everything is in [`mcp_readmodels_ro.py`](mcp_readmodels_ro.py). The data is fictional: a small online shop.

## Who guarantees read-only access?

The PostgreSQL account `agent_ro`, which has no right on customer data. `default_transaction_read_only` is only a guard rail, because the account can turn it off by itself. The real lock is the missing `GRANT`, and `check_lock.py` tests both.

```bash
.venv/bin/python check_lock.py    # tries to write without going through the MCP server
```

A sentence such as “you must not write” in a prompt guarantees nothing. And read only does not mean harmless, because whatever is read is sent to an LLM:

| Risk | Here | Answer |
| --- | --- | --- |
| Information disclosure | Customer data leaves for an LLM | The account sees the structure of the views, not their rows |
| Elevation of privilege | The agent lifts the read-only setting | It can, but gains nothing: no write right was ever granted |
| Denial of service | A heavy query slows production down | 3 connections at most, 3 seconds per query. Use a replica |

## The gate stays in CI

```bash
.venv/bin/python check_ci.py proposals/breaking.sql   # code 1
.venv/bin/python check_ci.py proposals/safe.sql       # code 0
```

PostgreSQL itself records which view reads which column (`pg_depend`): there is nothing to maintain by hand.

The MCP server **advises**, and an agent may ignore advice. `check_ci.py` **blocks**: run it in the CI of every repository.

## Use it for real

Run `init/04-readonly.sql` on a replica, adapt the schema names, set the `DB_*` variables, and fill `bi.report` with your own reports.

**Do not install it if** your views are defined in the repository the agent is working in, and no report is built on them outside.

## Limits

- Only views are followed. A query written in application code or in an ETL tool stays invisible.
- Reports are declared by hand in `bi.report`: the database cannot guess who looks at a view.
- `check_ci.py` recognizes `DROP COLUMN`, `RENAME COLUMN` and `ALTER COLUMN ... TYPE`. It does not see a `DROP TABLE`.

---

Same family: [EventCatalog](https://github.com/venantvr/Python.EventCatalog.MCP) · [ContextMap](https://github.com/venantvr/Python.ContextMap.MCP) · [Ownership](https://github.com/venantvr/Python.Ownership.MCP) · [Glossary](https://github.com/venantvr/Python.Glossary.MCP) · [Coupling](https://github.com/venantvr/Python.Coupling.MCP) · [ADR](https://github.com/venantvr/Python.ADR.MCP)

Teaching code, with the passwords and tokens of a local demonstration. Not production-ready.
