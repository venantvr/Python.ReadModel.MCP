import os

import psycopg
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from psycopg.rows import dict_row

mcp = MCPServer("store-readmodels-ro", instructions=(
    "Before renaming, dropping or changing the type of a column in the write_model schema, call column_impact. "
    "These answers are advice: only CI (check_ci.py) allows a migration."))

READ_MODELS = """
SELECT n.nspname || '.' || c.relname AS read_model,
       CASE c.relkind WHEN 'm' THEN 'materialized view' ELSE 'view' END AS type,
       obj_description(c.oid, 'pg_class') AS purpose
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'read_model' AND c.relkind IN ('v', 'm') ORDER BY 1"""

# PostgreSQL records by itself, in pg_depend, which view reads which column: nothing to maintain by hand.
IMPACT = """
WITH RECURSIVE link AS (
  SELECT DISTINCT r.ev_class AS view, d.refobjid AS source, d.refobjsubid AS column_number
  FROM pg_depend d JOIN pg_rewrite r ON r.oid = d.objid
  WHERE d.classid = 'pg_rewrite'::regclass AND d.refclassid = 'pg_class'::regclass AND r.ev_class <> d.refobjid
), affected AS (
  SELECT view, 1 AS level FROM link WHERE source = %(table_id)s AND column_number = %(column_number)s
  UNION
  SELECT link.view, affected.level + 1 FROM link JOIN affected ON link.source = affected.view
)
SELECT n.nspname || '.' || c.relname AS read_model, min(a.level) AS level
FROM affected a JOIN pg_class c ON c.oid = a.view JOIN pg_namespace n ON n.oid = c.relnamespace
GROUP BY 1 ORDER BY 2, 1"""


def query(sql: str, values: dict | None = None) -> list[dict]:
    try:
        with psycopg.connect(
            host=os.environ.get("DB_HOST", "127.0.0.1"),
            port=int(os.environ.get("DB_PORT", "15432")),
            dbname=os.environ.get("DB_NAME", "shop"),
            user=os.environ.get("DB_RO_USER", "agent_ro"),  # agent_ro only
            password=os.environ.get("DB_RO_PASS", "ro_pass"),
            connect_timeout=3, row_factory=dict_row,
        ) as conn:
            return conn.execute(sql, values).fetchmany(200)
    except psycopg.OperationalError:
        raise ToolError("Database unreachable. Run: docker compose up -d --wait") from None


def reports() -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    for row in query("SELECT name, team, read_model, critical FROM bi.report ORDER BY name"):
        found.setdefault(row.pop("read_model"), []).append(row)
    return found


@mcp.tool()
def list_read_models() -> list[dict]:
    """Every read view, what it is for and the BI reports built on it."""
    readers = reports()
    return [{**view, "reports": readers.get(view["read_model"], [])} for view in query(READ_MODELS)]


@mcp.tool()
def column_impact(table: str, column: str) -> dict:
    """Read models and reports affected if this column changes. Example: table='write_model.orders', column='status'."""
    target = query("""SELECT a.attrelid AS table_id, a.attnum AS column_number FROM pg_attribute a
                      JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
                      WHERE n.nspname || '.' || c.relname = %(table)s AND a.attname = %(column)s
                        AND a.attnum > 0 AND NOT a.attisdropped""", {"table": table, "column": column})
    if not target:
        raise ToolError(f"Unknown column: {table}.{column}. Write the table with its schema (write_model.orders).")
    readers = reports()
    affected = [{
        "read_model": view["read_model"],
        "certainty": "certain (reads the column)" if view["level"] == 1 else "possible (reads an affected view)",
        "reports": readers.get(view["read_model"], []),
    } for view in query(IMPACT, target[0])]
    return {"column": f"{table}.{column}", "no_known_impact": not affected, "affected_read_models": affected,
            "teams_to_notify": sorted({r["team"] for a in affected for r in a["reports"]})}


@mcp.tool()
def read_definition(read_model: str) -> str:
    """The SQL query that defines a read model. Gives the structure, never the data."""
    if read_model not in {view["read_model"] for view in query(READ_MODELS)}:
        raise ToolError(f"Unknown read model: {read_model}. Call list_read_models.")
    return query("""SELECT pg_get_viewdef(c.oid, true) AS sql FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname || '.' || c.relname = %(name)s""", {"name": read_model})[0]["sql"]


if __name__ == "__main__":
    mcp.run()
