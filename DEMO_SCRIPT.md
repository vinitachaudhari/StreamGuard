# Five-Minute Demo Script - StreamGuard

**Before:** `python scripts/run_demo.py` (creates history), then `streamlit run app.py`. Make sure `STREAMGUARD_DEMO_TOKEN` is *unset* so the 401 case is shown.

| Time | Do | Say |
|---|---|---|
| 0:00 | Open **Live Demo**, set a seed, click **Run ingestion now** | "Eight simulated sources, a bounded pool of four threads. Everything here is local and simulated; the retry code paths are real." |
| 0:45 | Show KPI cards: status `PARTIAL`, peak concurrency 4 | "One bad source doesn't stop the run." |
| 1:15 | Expand `inventory_api` and `payments_api` | "Two timeouts then success. Two 429s: it honors Retry-After but caps the wait. Each attempt is recorded." |
| 2:00 | Expand `legacy_inventory` (the faulty source) | "Always 500. It tries exactly four times with exponential backoff and jitter, then gives up and records why. This is the safe failure." |
| 2:45 | Expand `fulfilment_api` and `secure_reports_api` | "Malformed JSON and 401 are not retried: retrying cannot fix them." |
| 3:15 | **Source Health** page | "Health per source over all stored runs, with the last failure reason." |
| 3:45 | **Failure Investigation**: search `500`, then `missing fields` | "A searchable error log. Credentials are redacted before storage." |
| 4:15 | Run the same seed again; show 'Duplicates skipped' | "Primary key on source+record_id means reruns don't duplicate data." |
| 4:40 | Close | "Not a production observability service: no alerts or circuit breaker yet. Next steps are a circuit breaker and async ingestion." |

**Recovery story:** point out `inventory_api` and `payments_api` recovering via retries, versus `legacy_inventory` degrading safely.
