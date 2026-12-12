# Problem Statement - StreamGuard

## Business context
Data platforms ingest from internal and partner APIs. Those APIs fail in many ways, and an ingestion job that retries blindly, hangs, drops errors silently or leaks tokens in logs causes outages and data-quality incidents.

## Problem definition
Demonstrate, safely and locally, how a resilient ingestion layer should classify failures, retry only when sensible, bound all resource use, validate and de-duplicate data, record what happened, and expose that information to operators.

## Target users
Data engineers and platform engineers who own ingestion jobs; on-call analysts reading source health; interviewers assessing resilience thinking.

## Existing pain points
Unbounded retry loops; same retry policy for every error; unreadable stack traces; no run history; duplicate rows after reruns; secrets in logs; one broken source breaking the whole run.

## Functional requirements
FR1 source interface with offline simulation default and optional live source. FR2 scenarios: success, timeout, 5xx, malformed JSON, missing fields, 429. FR3 configurable timeout/retries/backoff. FR4 retryable vs non-retryable handling. FR5 bounded concurrent ingestion with thread-safe shared state. FR6 payload validation + normalization. FR7 persistent run history (status, elapsed, retries, record count, failure reason). FR8 data-quality checks, source health, failure trends, searchable error log. FR9 console to trigger runs, inspect, export. FR10 faulty source handled safely. FR11 credentials via environment only; redaction.

## Non-functional requirements
Offline by default; no secrets in repo; bounded retries/threads; deterministic with a seed; tests need no network; dashboard usable when sources fail.

## Scope
In: local simulation and console. **Out:** production monitoring, alert delivery, authentication, distributed scheduling, circuit breaking, Prometheus/OpenTelemetry export.

## Acceptance criteria
1. `python run.py` completes with run status `partial` and stores history. 2. Faulty source fails after exactly `max_attempts` and does not stop other sources. 3. Non-retryable errors are tried once. 4. Reruns add no duplicate records. 5. No `Bearer` tokens in stored errors. 6. Tests pass offline. 7. UI pages render with partial failures.

## Business value (qualitative)
Illustrates fewer duplicate loads, faster diagnosis from structured failure records, and safer behavior under failure. No quantitative benefit is claimed.

## Assumptions
Sources return JSON with a `data` list (or GeoJSON for the live source); record IDs are unique within a source; simulated latencies are illustrative.
