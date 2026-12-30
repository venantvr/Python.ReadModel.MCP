"""Proves that read-only access is enforced at the source: acts with the agent's account, without the MCP server."""
import os

import psycopg

# An account can turn default_transaction_read_only off by itself: that setting prevents accidents, not abuse.
# The real lock is the missing GRANT, which the last two attempts put to the test.
GUARD_RAIL_OFF = "SET default_transaction_read_only = off; "
ATTEMPTS = [
    ("read the report directory", "SELECT count(*) FROM bi.report", True),
    ("read the customers' emails", "SELECT customer_email FROM write_model.orders", False),
    ("read a read model", "SELECT * FROM read_model.customers_to_remind", False),
    ("delete a report", "DELETE FROM bi.report", False),
    ("create a table", "CREATE TABLE public.test (x int)", False),
    ("delete, guard rail turned off", GUARD_RAIL_OFF + "DELETE FROM bi.report", False),
    ("create, guard rail turned off", GUARD_RAIL_OFF + "CREATE TABLE public.test (x int)", False),
]

failures = 0
for what, sql, allowed in ATTEMPTS:
    with psycopg.connect(host=os.environ.get("DB_HOST", "127.0.0.1"), port=os.environ.get("DB_PORT", "15432"),
                         dbname="shop", user="agent_ro", password="ro_pass", autocommit=True) as conn:
        try:
            for statement in sql.split(";"):  # one statement at a time, otherwise the SET has no effect yet
                conn.execute(statement)
            passed, detail = True, "accepted"
        except psycopg.Error as error:
            passed, detail = False, str(error).splitlines()[0]
    as_expected = passed == allowed
    failures += not as_expected
    print(f"{'ok' if as_expected else 'PROBLEM'}  {what:30} -> {detail}")
raise SystemExit(1 if failures else 0)
