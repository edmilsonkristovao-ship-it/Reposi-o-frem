# RIGOR Framework

**Local-first, auditable file automation for Python.**

RIGOR is an independent open-source toolkit designed for small teams and
developers who need reproducible file ingestion without a database server or
cloud service. RIGOR 0.2 is a working core with optional Excel profiling and data contracts, not a full enterprise ETL platform.

## Features

- SHA-256 content-addressed file archives and duplicate detection
- SQLite ingestion history and status events
- Streaming UTF-8 CSV quality profiles, including blank/malformed rows and missing values
- Declarative JSON CSV data contracts (required values, integer, decimal, ISO dates, boolean, extra columns)
- Optional read-only XLSX worksheet profiling; never evaluates formulas
- Non-destructive folder polling
- SQLite snapshots and archive integrity verification
- JSON status reports, standard-library runtime, no network calls

## Quick start

Python 3.10+ and pip are required. From the repository directory:

```sh
python -m pip install .
rigor --root demo init
rigor --root demo ingest examples/sample.csv
rigor --root demo ingest examples/sample.csv
rigor --root demo status
rigor --root demo verify
rigor --root demo backup
rigor --root demo report
```

The second ingestion is a duplicate. The original source remains unchanged.
The archive uses the digest as a filename; source names and quality information
are stored in SQLite. For CSV files with semicolons, pass `--delimiter ";"`.

To use the polling workflow, drop files into `demo/operation/inbox`, then run:

```sh
rigor --root demo watch --once
rigor --root demo watch --interval 5
```

Press Ctrl+C to stop the continuous watcher. In production, producers should
write to a temporary file outside the inbox and atomically move completed files
into it. The watcher processes each observed file signature once per running
session and retries after a change or restart. Restarting is safe for valid
duplicates. Files are not deleted or moved from the input directory.

## Commands

| Command | Purpose |
| --- | --- |
| init | Initialize workspace |
| profile FILE | Inspect CSV without creating a workspace |
| check FILE CONTRACT | Validate CSV against JSON contract; exit 1 for failed checks |
| profile-excel FILE | Profile XLSX worksheets (optional extra) |
| ingest FILE | Archive, validate and record one file |
| watch | Poll inbox (--once or --interval) |
| status | Aggregate records and events |
| verify | Check recorded archive objects against their digest |
| backup | Create a consistent SQLite snapshot |
| report | Write aggregate JSON report |

## Scope and limitations

- CSV is supported for structured ingestion profiling; other inputs are archived
  as opaque bytes. XLSX profiling is an explicit, read-only command using the
  optional extra; it does not automatically validate ingested XLSX files. Contracts
  validate CSV explicitly and do not modify or gate ordinary ingestion. Schema
  mapping, date normalization, quarantine, GUI and connectors are planned.
- Malformed CSV or duplicate/empty headers are rejected. Blank rows and missing
  values are reported, not silently deleted.
- SQLite snapshots do not contain archived file bytes. Back up the entire
  workspace using a separate coordinated strategy for full disaster recovery.
- SQLite and file storage are not a single atomic transaction. A crash after
  placing an object but before committing its ledger entry can leave an orphan.
  Re-ingesting the same content can adopt a verified orphan.
- The workspace is intended for a trusted local user, not as a security sandbox.
  Do not point it at untrusted shared directories. It does not enforce OS access
  controls or encryption. Audit history is not tamper-proof.
- File metadata checks are best effort; use atomic producer delivery.
- No claims about adoption, download counts or performance are made.

## Data quality and Excel

```sh
rigor check examples/sample.csv examples/contract.json
python -m pip install ".[excel]"
rigor profile-excel your-workbook.xlsx
python examples/run_demo.py
```

Contract results include issue codes and column names but not offending cell values.
Dates must use YYYY-MM-DD. Decimal values must be finite. Excel formulas are
inspected as text, without evaluating them. Use trusted workbooks only; do not
expose parsing to untrusted uploads as a network service.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

See [Architecture](docs/architecture.md), [Contributing](CONTRIBUTING.md) and
[Security](SECURITY.md). Licensed under MIT.
