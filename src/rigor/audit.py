"""SQLite audit events and aggregate reporting."""
from datetime import datetime, timezone
from contextlib import closing
import json
import os
import tempfile

def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def event(con, status, source, digest=None, detail=""):
    con.execute("INSERT INTO events(timestamp,status,source_name,digest,detail) VALUES (?,?,?,?,?)",
                (now(), status, source, digest, detail))

def summary(workspace):
    with closing(workspace.connect()) as con:
        counts = {r["status"]: r["n"] for r in con.execute(
            "SELECT status, COUNT(*) AS n FROM events GROUP BY status")}
        row = con.execute("SELECT COUNT(*) AS n, COALESCE(SUM(size),0) AS bytes FROM artifacts").fetchone()
        return {"artifacts": row["n"], "archived_bytes": row["bytes"], "events": counts}

def write_report(workspace):
    data = {"generated_at": now(), **summary(workspace)}
    fd, filename = tempfile.mkstemp(prefix="report-", suffix=".tmp", dir=workspace.reports)
    path = workspace.reports / "summary.json"
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(filename, path)
    finally:
        if os.path.exists(filename): os.unlink(filename)
    return path
