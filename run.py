"""CLI:  python run.py [--runs N] [--seed S] [--live] [--reset]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from streamguard.ingest import run_ingestion  # noqa: E402
from streamguard.store import Store  # noqa: E402
from streamguard.utils import load_config, setup_logging  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Run StreamGuard ingestion (offline simulation by default)")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--seed", type=int, default=1, help="first seed; each run uses seed, seed+1, ...")
    ap.add_argument("--live", action="store_true", help="also call the optional live public API (needs internet)")
    ap.add_argument("--db", type=Path, default=None)
    args = ap.parse_args()
    setup_logging(log_file=ROOT / "logs" / "streamguard.log")
    store = Store(args.db) if args.db else Store()
    cfg = load_config()
    for i in range(args.runs):
        r = run_ingestion(store, cfg, seed=args.seed + i, include_live=args.live)
        print(f"\n{r['run_id']}  status={r['status']}  new={r['records_new']} dup={r['records_duplicate']} "
              f"rejected={r['records_rejected']}  max_concurrency={r['max_concurrency']}  {r['elapsed_s']}s")
        for s in r["results"]:
            print(f"  {s.source:<20} {s.status:<9} attempts={len(s.attempts)} {s.failure_type or '-':<20} {s.failure_reason[:60]}")
    print(f"\nHistory stored in {store.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
