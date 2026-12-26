"""Non-destructive polling; unchanged files are not reprocessed per run."""
import time
import csv
from .ingest import ingest

def scan(workspace, previous=None, delimiter=","):
    previous = {} if previous is None else previous
    current = {}
    results = []
    for path in sorted(workspace.inbox.iterdir()):
        if path.is_symlink() or not path.is_file() or path.name.startswith("."):
            continue
        try:
            st = path.stat()
            signature = (st.st_size, st.st_mtime_ns, st.st_ino)
            current[path.name] = signature
            if previous.get(path.name) != signature:
                results.append({"file": path.name, **ingest(workspace, path, delimiter)})
        except (OSError, ValueError, UnicodeError, csv.Error) as exc:
            results.append({"file": path.name, "status": "error", "detail": str(exc)})
    return current, results

def watch(workspace, interval, delimiter=","):
    if interval <= 0:
        raise ValueError("Interval must be positive")
    previous = {}
    while True:
        previous, results = scan(workspace, previous, delimiter)
        yield results
        time.sleep(interval)
