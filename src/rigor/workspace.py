"""Explicit workspace boundaries and durable local state."""
from pathlib import Path
from dataclasses import dataclass
import sqlite3
from contextlib import closing

SCHEMA = """
CREATE TABLE IF NOT EXISTS artifacts (
 digest TEXT PRIMARY KEY, source_name TEXT NOT NULL, size INTEGER NOT NULL,
 stored_path TEXT NOT NULL, received_at TEXT NOT NULL, profile_json TEXT
);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, status TEXT NOT NULL,
 source_name TEXT NOT NULL, digest TEXT, detail TEXT NOT NULL
);
"""

@dataclass(frozen=True)
class Workspace:
    root: Path

    def __post_init__(self):
        object.__setattr__(self, "root", Path(self.root).resolve())

    @property
    def inbox(self): return self.root / "operation" / "inbox"
    @property
    def archive(self): return self.root / "files" / "archive"
    @property
    def staging(self): return self.root / "operation" / "staging"
    @property
    def database(self): return self.root / "data" / "memory.sqlite3"
    @property
    def backups(self): return self.root / "data" / "backups"
    @property
    def reports(self): return self.root / "operation" / "reports"

    def initialize(self):
        for directory in (self.inbox, self.archive, self.staging,
                          self.database.parent, self.backups, self.reports):
            directory.mkdir(parents=True, exist_ok=True)
            if not directory.resolve().is_relative_to(self.root):
                raise ValueError(f"Directory escapes workspace: {directory}")
        if self.database.is_symlink():
            raise ValueError("Database cannot be a symbolic link")
        with closing(self.connect()) as con, con:
            con.executescript(SCHEMA)
        return self

    def connect(self):
        if self.database.is_symlink():
            raise ValueError("Database cannot be a symbolic link")
        con = sqlite3.connect(self.database, timeout=30)
        con.row_factory = sqlite3.Row
        return con
