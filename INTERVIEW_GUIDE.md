# Interview Guide - StreamGuard

> **Make it yours.** These projects are teaching scaffolds. Before you put one on your CV, read every module, run it, break it on purpose, change something meaningful (a rule, a metric, a chart), and be able to explain each design choice in your own words. In interviews, be transparent about what you built, what was provided in the course, and what is simulated or future work. Never claim production use, users, or performance numbers you did not measure.

## 30-second pitch
StreamGuard is a local-first reliability console that ingests eight simulated APIs, including deliberately faulty ones, using timeouts, bounded retries, exponential backoff and a bounded thread pool. It validates payloads, de-duplicates records in SQLite, records every attempt and failure with credentials redacted, and shows source health, failure trends and a searchable error log in Streamlit.

## Two-minute technical explanation
Each source implements a small `fetch(attempt, seed, timeout)` interface; the offline simulator replays bundled synthetic payloads with scripted scenarios (timeouts, 429, 500, malformed JSON, auth failure, schema drift). `fetch_source` wraps one source: it enforces the timeout, classifies each failure as retryable or not, backs off exponentially with jitter, and caps attempts. Responses are parsed and validated per record; bad records become rejects with reasons. A thread pool (default 4, hard cap 8) runs sources concurrently; shared counters use a lock; the main thread then saves the run to SQLite in one transaction, ignoring records already stored. Analytics functions turn the tables into health, trend, quality and error-log views for the console.

## What each module does
| Module | Responsibility |
|---|---|
| `sources.py` | Simulated and live source classes behind one `fetch` interface. |
| `client.py` | `RetryPolicy`, `fetch_source`, `RunMetrics`, result dataclasses. |
| `errors.py` | Failure taxonomy and retryable/non-retryable decision. |
| `validation.py` | JSON extraction, per-record validation and normalization. |
| `ingest.py` | Bounded thread pool run orchestration. |
| `store.py` | SQLite schema and transactional persistence. |
| `analytics.py` | Health, trends, data quality, error log (DataFrames). |
| `utils.py` | Config, logging, credential redaction. |

## Architecture in an interview (how to say it)
Say: 'Sources are plug-ins behind one interface. A resilient client handles failure policy. A thread pool fans out, a single writer persists, and the dashboard only reads SQLite.'

## Data flow in one breath
config -> sources (simulated or live) -> fetch_source (timeout/retry/backoff) -> JSON parse -> record validation -> SourceResult -> main thread -> SQLite (runs, source_runs, attempts, rejects, records) -> analytics -> Streamlit.

## Why these tools
`requests` for the optional live source; `concurrent.futures` for a bounded pool; `threading.Lock` for shared counters; SQLite for zero-setup history; Pandas for analytics tables; Streamlit/Plotly for the console; dataclasses for explicit result objects.

## Five important technical decisions
1. **Explicit failure taxonomy** - `FetchError(error_type, retryable)` makes retry policy visible and testable.
2. **Pure, attempt-indexed simulator** - deterministic, thread-safe, easy to test.
3. **Single-writer persistence** - workers return results; only the main thread writes to SQLite.
4. **Bounded everything** - max attempts, max delay, max workers, timeout all have hard limits.
5. **Redaction at the storage boundary** - secrets cannot reach logs or the DB even if an exception message contains them.

## Ten likely questions (with model answers)
**Q1. Which failures do you retry and which not?**

Retryable: timeouts, connection errors, HTTP 408/500/502/503/504 and 429. Not retryable: other 4xx (400/401/403/404), malformed JSON, wrong structure, and schema validation failures, because repeating the same request cannot fix them and would just add load. The decision lives in `errors.py` (`error_for_status`) so it is explicit and testable.

**Q2. How does backoff work and why jitter?**

Delay = min(max_delay, base x 2^(attempt-1)) x (1 + random jitter up to 20%). Exponential growth gives a struggling server room to recover; the cap bounds waiting; jitter prevents many clients retrying in lock-step. The jitter RNG is seeded per source so runs are reproducible.

**Q3. How do you guarantee retries are bounded?**

`for attempt in range(1, max_attempts + 1)`; `RetryPolicy` rejects `max_attempts` outside 1-10; backoff delay is capped; Retry-After from the server is also capped at `max_delay_s`. A test asserts a permanently failing source is called exactly `max_attempts` times.

**Q4. Why threads rather than asyncio or multiprocessing?**

The work is I/O-bound (waiting on HTTP), so threads give real concurrency with simple blocking code and `requests`. Multiprocessing would add overhead without a CPU-bound task; asyncio would need an async HTTP client. The pool is bounded (config, hard cap 8).

**Q5. What shared state exists and how is it protected?**

`RunMetrics` counters (attempts, failures, in-flight, peak in-flight) are updated from worker threads under a `threading.Lock`. Each worker otherwise returns its own `SourceResult`; only the main thread writes to SQLite, so there is a single writer and no shared connection.

**Q6. How do you prevent duplicate records?**

`records` has primary key `(source, record_id)` and inserts use `INSERT OR IGNORE`. Re-running the same data adds 0 new rows and reports the skipped count as duplicates; a test checks this.

**Q7. How do you avoid leaking credentials?**

Tokens come from environment variables at request time and are never in code or config. `redact_headers` masks sensitive header names and `redact_text` strips Bearer tokens and secret query parameters before any message is stored or logged. A test checks stored errors contain no `Bearer` text.

**Q8. Why isn't malformed JSON retried?**

A 200 with truncated JSON usually means a server bug or contract problem; retrying rarely helps. It is classified `malformed_json`, recorded, and the source is marked failed while the run continues. This can be made configurable if a source is known to truncate transiently.

**Q9. Is the offline simulation honest? Is time actually waiting?**

Failures are scripted (and labelled simulated) but the retry/backoff code paths are real. `time_scale` shortens real sleeping (default 0.02) so demos are fast; the nominal latency/backoff is accumulated as `simulated_elapsed_s`, which is what the console reports, while `elapsed_s` is real wall time.

**Q10. How is the simulator deterministic and thread-safe?**

`SimulatedSource.fetch` is a pure function of (scenario, attempt number, seed, source name); the attempt number is passed in rather than counted inside the object, so there is no mutable state to race on.

More questions: [docs/interview_questions.md](docs/interview_questions.md).

## Five realistic failure scenarios
1. **Timeouts** -> retried with backoff up to the bound; recorded per attempt.
2. **Persistent HTTP 500 (`legacy_inventory`)** -> retries exhausted, source marked failed, other sources unaffected.
3. **HTTP 429** -> honors `Retry-After` (capped) and succeeds on a later attempt.
4. **Malformed JSON / schema drift** -> not retried; failure or per-record rejects stored with reasons.
5. **401 missing token** -> non-retryable `auth_error`; set `STREAMGUARD_DEMO_TOKEN` to see the secured source succeed.

## Three realistic improvements for a future version
1. Add a circuit breaker and per-source rate limiting.
2. Add alert rules (e.g. 3 consecutive failures) and webhook notifications.
3. Switch to async HTTP for large source counts and export metrics in Prometheus format.

## What must change before production
Real authentication/authorization on the console, secret management (vault), metrics/log export to an observability platform, a durable queue, per-source SLAs and alerting, TLS and network policy review, load testing, and a database that supports concurrent writers. This project is a teaching demo.

## Skills this project demonstrates
Python classes, dataclasses and protocols, Exception design and error taxonomy, Retries, backoff, timeouts, Threading with locks and bounded pools, JSON validation and normalization, SQLite and SQL idempotency, Pandas analytics, Streamlit/Plotly dashboards, Logging and secret redaction, Testing with test doubles

## Suggested GitHub repository description
> Local API-reliability console: simulated flaky sources, bounded retries with backoff, threaded ingestion, SQLite run history and a Streamlit monitoring UI (offline demo).

**Topics:** python, api, retries, exponential-backoff, concurrency, sqlite, observability, streamlit, data-engineering, portfolio-project

## Checklist before publishing
- [ ] Replace `<YOUR NAME>` in `LICENSE` and `pyproject.toml`; read the license terms.
- [ ] Run the app and tests on your own machine; paste *your* real test output in the README.
- [ ] Capture screenshots into `docs/screenshots/` and link them in the README (none are shipped - none could be generated here).
- [ ] Change at least one rule/metric/page and document it in the README "What I changed" section.
- [ ] Keep the "synthetic data / simulated" labels. Do not remove limitations.
- [ ] Confirm no `.env`, logs or database files are committed (`git status`).
- [ ] Be ready to explain every file. If you cannot, simplify it until you can.
