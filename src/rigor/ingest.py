"""Content-addressed archival with duplicate detection and audit history."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import tempfile
from .audit import now, event
from .validate import profile_csv

def digest_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def ingest(workspace, source, delimiter=","):
    source = Path(source)
    if source.is_symlink() or not source.is_file():
        raise ValueError("Source must be a regular, non-symlink file")
    if workspace.root == source.resolve() or (source.resolve().is_relative_to(workspace.root)
            and not source.resolve().is_relative_to(workspace.inbox.resolve())):
        raise ValueError("Workspace inputs must be in the inbox")
    fd, temporary = tempfile.mkstemp(dir=workspace.staging, prefix="ingest-")
    temp = Path(temporary)
    digest = None
    try:
        original = source.stat()
        h = hashlib.sha256()
        size = 0
        with os.fdopen(fd, "wb") as target, source.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk); size += len(chunk); target.write(chunk)
            target.flush(); os.fsync(target.fileno())
        final = source.stat()
        if (original.st_size, original.st_mtime_ns, original.st_ino) != (
                final.st_size, final.st_mtime_ns, final.st_ino) or size != original.st_size:
            raise ValueError("Source changed during copy; retry after file stabilizes")
        digest = h.hexdigest()
        profile = profile_csv(temp, delimiter) if source.suffix.lower() == ".csv" else None
        if profile and profile["malformed_rows"]:
            raise ValueError(f"CSV has {profile['malformed_rows']} malformed row(s)")
        dest = workspace.archive / digest
        with closing(workspace.connect()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            existing = con.execute("SELECT * FROM artifacts WHERE digest=?", (digest,)).fetchone()
            if dest.is_symlink():
                raise ValueError("Archive entry cannot be a symbolic link")
            if existing:
                if not dest.is_file() or digest_file(dest) != digest:
                    raise ValueError("Archive integrity mismatch for known digest")
                event(con, "duplicate", source.name, digest)
                return {"status": "duplicate", "digest": digest}
            if dest.exists():
                if not dest.is_file() or digest_file(dest) != digest:
                    raise ValueError("Existing archive entry has unexpected content")
            else:
                os.replace(temp, dest)
            con.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?)",
                        (digest, source.name, size, str(dest.relative_to(workspace.root)),
                         now(), json.dumps(profile) if profile is not None else None))
            event(con, "ingested", source.name, digest)
        return {"status": "ingested", "digest": digest, "profile": profile}
    except Exception as exc:
        with closing(workspace.connect()) as con, con:
            event(con, "error", source.name, digest, type(exc).__name__ + ": " + str(exc))
        raise
    finally:
        temp.unlink(missing_ok=True)
