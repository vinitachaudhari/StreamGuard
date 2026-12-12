# Technical Decisions - StreamGuard

| Decision | Why | Alternatives | Trade-off |
|---|---|---|---|
| Threads (`ThreadPoolExecutor`) | I/O-bound work, simple blocking code | asyncio, multiprocessing | GIL irrelevant here; thread count must be bounded |
| Offline simulator as default | Reproducible demo, no network | Mock server, VCR cassettes | Failures are scripted, not organic |
| Attempt-indexed pure simulator | No shared mutable state | Stateful counters in the object | Caller passes attempt number |
| `FetchError.retryable` | Retry policy is explicit | Retrying all exceptions | More upfront classification |
| Retry-After honored but capped | Respect servers without unbounded waits | Ignore header | May retry sooner than asked |
| SQLite | Zero setup, SQL + Pandas | JSON files, Postgres | Single writer, local only |
| Single-writer persistence | Avoids SQLite thread issues | Per-thread writes with locks | Results saved only at end of run |
| `time_scale` sleep scaling | Fast demos while exercising real code | Real sleeps, fake clock | Wall time understates nominal time (reported separately) |
| Redaction in `utils` | One tested choke point | Hope nobody logs secrets | Regex-based, not perfect |
| Streamlit | Quick interactive console | Grafana, Dash | Not a real-time monitoring tool |

## Known limitations
No circuit breaker, alerts, auth on the console or metric export; USGS live path untested here; failures in the simulator repeat identically for a given seed; schemas are code-defined, not configurable.
