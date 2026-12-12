# StreamGuard - API Reliability, Data Quality and Operational Monitoring Console

A **local demonstration** of how a resilient Python ingestion layer behaves when APIs fail, plus a compact monitoring console. It is **not** a production observability service.

> **Everything runs offline by default.** Payloads are bundled synthetic data and the failures (timeouts, 429, 500, malformed JSON, auth errors, schema drift) are *simulated and scripted*. One optional live public API (USGS earthquake feed, no key) exists behind `--live`; it was **not tested** in the build environment (no internet), so treat it as untested until you try it.

## Business problem
Pipelines depend on APIs that time out, rate-limit, return malformed or drifting payloads, or go down. Teams need ingestion that retries sensibly, fails safely, never loops forever, never leaks credentials, and shows what happened. See [PROBLEM_STATEMENT.md](PROBLEM_STATEMENT.md).

## Features
- Source interface with `SimulatedSource` (offline, default) and `LiveHTTPSource` (optional, USGS GeoJSON).
- Scenarios: healthy, flaky timeouts, rate limit (429 + Retry-After), seeded intermittent failures, schema drift, malformed JSON, auth required (401), and an **intentionally faulty** always-500 source.
- Configurable timeout, bounded retries, exponential backoff + jitter, retryable vs non-retryable classification.
- Bounded thread pool (default 4, hard cap 8) with lock-protected shared counters.
- Payload validation and normalization; per-record rejects with reasons.
- SQLite run history: runs, per-source results, every attempt, rejects, de-duplicated normalized records.
- Console: **Live Demo** (trigger a run, expected-vs-actual per source, attempt timeline), **Source Health**, **Ingestion Runs** (trend charts, drill-down, exports), **Data Quality**, **Failure Investigation** (searchable error log).
- Credentials only via environment variables; sensitive headers/tokens redacted before storage.

## Technology stack
Python 3.11+, `requests` (optional live source), `concurrent.futures` + `threading`, `sqlite3`, **Pandas**, **Streamlit**, **Plotly**, pytest/unittest. No Docker, cloud or paid services.

## Architecture overview
Sources -> `fetch_source` (timeout/retry/backoff) -> validation -> thread pool results -> single-writer SQLite -> analytics -> Streamlit. Diagram in [ARCHITECTURE.md](ARCHITECTURE.md).

## Quick start (first 15 minutes)

**Prerequisites:** Python 3.11 or newer (`python --version`), `pip`, a terminal, ~300 MB disk. No internet is needed *after* installing dependencies. No accounts, API keys or paid services.

**1. Open the project folder** (the folder that contains `run.py` and `app.py`):

```bash
cd Python_Interview_Portfolio_Projects/project_2_streamguard
```

**2. Create and activate a virtual environment**

| OS | Commands |
|---|---|
| Windows (PowerShell) | `python -m venv .venv` then `.venv\Scripts\Activate.ps1` |
| Windows (cmd) | `python -m venv .venv` then `.venv\Scripts\activate.bat` |
| macOS / Linux | `python3 -m venv .venv` then `source .venv/bin/activate` |

If PowerShell blocks activation: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and retry.

**3. Install dependencies** (run inside the activated environment, inside this folder):

```bash
pip install -r requirements-dev.txt
```

**4. Sample data:** already included in `data/`. To regenerate it (same seed => same files): `python scripts/generate_sample_data.py`

**5. Run the ingestion (offline simulation):**

```bash
python run.py --runs 3
```

**Expected first result:** a table of 8 sources per run, e.g. `orders_api success attempts=1`, `inventory_api success attempts=3` (2 timeouts then success), `payments_api success attempts=3` (two HTTP 429s), `partner_feed degraded` (16 of 80 records rejected), `fulfilment_api failed malformed_json attempts=1`, `secure_reports_api failed auth_error attempts=1`, `legacy_inventory failed server_error attempts=4`, run status `partial`, and `new=514` records on the first run (`dup=514` on a repeat).

**6. Launch the interface:**

```bash
streamlit run app.py
```

Streamlit prints a local URL (normally http://localhost:8501) and opens your browser. On first launch the app executes 5 simulated runs if the history database is empty, then opens on **Live Demo**; press **Run ingestion now**.

**7. Run the tests:**

```bash
python -m pytest -q          # or, without pytest installed:  python -m unittest discover -s tests
```

**8. Stop the app:** press `Ctrl+C` in the terminal that runs Streamlit. Deactivate the environment with `deactivate`.

**Common fixes:** `ModuleNotFoundError` -> the environment is not activated or step 3 was skipped. Port busy -> `streamlit run app.py --server.port 8502`. More in [docs/troubleshooting.md](docs/troubleshooting.md).


## Trying the failure scenarios
- `python run.py --runs 5` prints per-source outcomes; run the same seed twice to see deterministic behavior and **0 new records** on the repeat.
- **Authenticated source:** in the same terminal set a placeholder token (Windows PowerShell `$env:STREAMGUARD_DEMO_TOKEN="demo"`; macOS/Linux `export STREAMGUARD_DEMO_TOKEN=demo`) and rerun; `secure_reports_api` then succeeds. The token is never stored.
- **Live API (optional, needs internet):** `python run.py --live`. Verify the provider's current terms of use before relying on it.
- Edit `config/sources.json` (`retry_policy`, `max_workers`) to see different behavior.

## Sample data
`data/simulated/*.json` (5 files, generated by `scripts/generate_sample_data.py`, seed 7). `partner_feed.json` has injected drift: missing fields, string/negative amounts, an unknown status, a renamed key and a non-object entry (16 of 80 records are rejected). Details: [docs/data_dictionary.md](docs/data_dictionary.md).

## Expected outputs
Run history in `data/runtime/streamguard.db` (git-ignored), logs in `logs/streamguard.log`. A first seeded run stores **514 new records** and **16 rejects**; repeating the same data stores 0 new records. A sample is in `docs/expected_output/`.

## Configuration
`config/sources.json` (sources, scenarios, retry policy, worker count). Secrets: environment variables only, see `.env.example` (placeholders). Do not put tokens in config files.

## Testing
```bash
python -m pytest -q        # or: python -m unittest discover -s tests
```
Verified with `python -m unittest discover -s tests`: **23 tests, OK** (Python 3.12.3, pandas 3.0.2). pytest itself was not installable in the build environment; run it on your machine and record your own result. Tests need no network.

## Limitations and future work
Local only; SQLite single writer; simulated failures are scripted, not real outages; no alerting, auth on the console, circuit breaker or metrics export; the live USGS path is untested here; Streamlit UI was not launched in the build environment. Future: circuit breaker, alert rules, async ingestion, Prometheus metrics.

## Attribution
Synthetic payloads and simulated APIs created for teaching. USGS data (optional live mode) is provided by the U.S. Geological Survey; check their terms before use. See `LICENSE`.
