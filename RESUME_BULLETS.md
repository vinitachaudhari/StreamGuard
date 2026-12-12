# Resume Bullets - StreamGuard

Replace every `[X]` with a number **you measured yourself** (run it, time it, count it). If you did not measure it, delete the number. Do not claim users, revenue, production deployment or speed-ups you did not observe.

1. Built a Python API-ingestion framework (simulated sources) with timeouts, bounded retries, exponential backoff with jitter and retryable/non-retryable error classification, covered by [N] offline tests.
2. Implemented bounded concurrent ingestion with lock-protected shared metrics and single-writer SQLite persistence, de-duplicating records on (source, record_id) so reruns add no duplicates.
3. Developed a Streamlit reliability console (source health, failure trends, data-quality and searchable error log) with credential redaction and a deliberately faulty source to demonstrate safe degradation.

**Label honestly:** this is a portfolio project on synthetic data. Say so ("synthetic data", "simulated sources"). If part of the code came from a course template, say you extended it and name what you changed.
