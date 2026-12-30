"""The gate: exits with code 1 if an SQL migration breaks a read model.

    .venv/bin/python check_ci.py proposals/breaking.sql

Recognizes DROP COLUMN, RENAME COLUMN and ALTER COLUMN ... TYPE, on a table written as schema.table.
"""
import re
import sys
from pathlib import Path

from mcp_readmodels_ro import column_impact

TABLE = re.compile(r"ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?([\w.]+)(.*?);", re.I | re.S)
COLUMN = re.compile(r"DROP\s+COLUMN\s+(?:IF\s+EXISTS\s+)?(\w+)|RENAME\s+COLUMN\s+(\w+)"
                    r"|ALTER\s+COLUMN\s+(\w+)\s+(?:SET\s+DATA\s+)?TYPE", re.I)

if len(sys.argv) < 2:
    sys.exit("Usage: check_ci.py migration.sql [other.sql ...]")

rejected = 0
for path in sys.argv[1:]:
    sql = re.sub(r"--.*", "", Path(path).read_text(encoding="utf-8"))
    broken = []
    for table, rest in TABLE.findall(sql):
        for match in COLUMN.findall(rest):
            impact = column_impact(table.lower(), next(filter(None, match)).lower())
            if not impact["no_known_impact"]:
                broken.append(impact)
    print(f"{'REJECTED' if broken else 'ACCEPTED'}  {path}")
    for impact in broken:
        rejected += 1
        print(f"          {impact['column']} feeds: {', '.join(a['read_model'] for a in impact['affected_read_models'])}")
        print(f"          teams to notify: {', '.join(impact['teams_to_notify'])}")
sys.exit(1 if rejected else 0)
