# Architecture

The CLI provides orchestration over independent standard-library modules:

- workspace: directory contract and SQLite schema.
- ingest: staged copying, SHA-256, duplicate lookup and durable archival.
- validate: streaming data profiling, without modifying original rows.
- contracts: streaming CSV schema and value validation; explicit read-only check.
- excel: optional read-only XLSX profiles, independent of ingestion.
- watch: polling adapter that tracks observed file signatures.
- audit: event ledger and atomic JSON report.
- backup: SQLite online backup and integrity check.

Flow: source → stage → hash and profile → serialized ledger transaction →
content-addressed archive → audit → report. Inputs are never overwritten.
A known digest is verified before being reported as a duplicate. Archive objects
are independent of source filenames, avoiding name collisions.

SQLite writes use parameterized SQL and a serialized write transaction. The
database stores source basenames and CSV header information; treat that state
as potentially sensitive. Files can contain arbitrary data, which the toolkit
does not upload anywhere. Workspace integrity depends on filesystem permissions.
