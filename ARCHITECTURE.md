# Architecture - StreamGuard

```mermaid
flowchart TB
  CFG[config/sources.json] --> ING[ingest.py<br/>ThreadPoolExecutor<br/>max 4, cap 8]
  ING -->|one task per source| F[client.fetch_source<br/>timeout, retry, backoff]
  F --> S1[SimulatedSource<br/>data/simulated/*.json]
  F --> S2[LiveHTTPSource<br/>optional, requests]
  F --> V[validation.py<br/>parse + per-record checks]
  V --> R[SourceResult]
  M[RunMetrics<br/>Lock-protected counters] -.-> F
  R --> ING
  ING -->|main thread, single writer| DB[(SQLite<br/>runs, source_runs, attempts,<br/>rejects, records)]
  DB --> A[analytics.py]
  A --> UI[app.py Streamlit console]
  UI -->|Run ingestion now| ING
```

## Components
`sources.py` (source implementations), `client.py` (policy + per-source execution), `errors.py` (taxonomy), `validation.py` (schemas: orders, inventory, payments, telemetry, earthquakes), `ingest.py` (fan-out and fan-in), `store.py` (SQLite), `analytics.py` (read-side DataFrames), `utils.py` (config, logging, redaction).

## Data flow
1. Config lists sources and retry policy. 2. Each worker calls `fetch_source`: attempt -> response -> classify -> maybe back off -> repeat up to `max_attempts`. 3. A 200 body is parsed, structure-checked and validated per record, producing valid records and rejects. 4. Workers return `SourceResult`s. 5. The main thread persists everything in one transaction. 6. The console reads SQLite via Pandas.

## Contracts
Input: JSON object with a `data` list per source (fields per schema in the data dictionary). Output tables: see [docs/data_dictionary.md](docs/data_dictionary.md). Exports: runs, normalized records, error log as CSV from the UI.

## Error handling
`FetchError` (retryable flag) for transport/status problems; `PayloadError` for unusable bodies (never retried); per-record validation errors become rejects; an unexpected exception in a worker is converted to a failed `SourceResult` (`internal_error`) and logged with traceback so a bug in one source cannot kill the run.

## Storage design
SQLite file `data/runtime/streamguard.db`. `records` has PK `(source, record_id)`; `INSERT OR IGNORE` provides idempotent loads. One transaction per run.

## Concurrency design
Workers share only the `RunMetrics` object (Lock) and read-only config. The simulator holds no mutable state. SQLite is touched from the main thread only.

## Scalability considerations
Threads suit tens of I/O-bound sources. For hundreds, use asyncio or a task queue; for multi-writer or multi-host operation, use Postgres and a metrics backend. Future work, not implemented.
