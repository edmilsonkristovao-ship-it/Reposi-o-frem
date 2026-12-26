"""Consistent snapshots of the SQLite database (not archive files)."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import os

def backup_database(workspace):
    fd, tmp = tempfile.mkstemp(dir=workspace.backups, suffix=".tmp")
    os.close(fd)
    try:
        with closing(workspace.connect()) as source, closing(sqlite3.connect(tmp)) as target:
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Backup integrity check failed")
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        final = workspace.backups / f"memory-{stamp}.sqlite3"
        os.replace(tmp, final)
        return final
    finally:
        Path(tmp).unlink(missing_ok=True)
