"""Entry point: generate calls, check them, print a report."""

import argparse
import os
import time
from collections import Counter

from src.generator import generate_calls
from src.metrics import call_level_score, latency_percentiles, score_verdicts
from src.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Voice agent safety checker")
    parser.add_argument("--calls", type=int, default=100_000)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print(f"Generating {args.calls:,} calls (seed={args.seed})...")
    labeled = generate_calls(args.calls, seed=args.seed)
    calls = [lc.call for lc in labeled]

    print(f"Checking with {args.workers} worker(s)...")
    start = time.perf_counter()
    verdicts = run_pipeline(calls, workers=args.workers)
    elapsed = time.perf_counter() - start

    print("\n=== Throughput ===")
    print(f"{len(calls):,} calls in {elapsed:.2f}s = {len(calls) / elapsed:,.0f} calls/sec")

    print("\n=== Verdicts ===")
    for status, count in sorted(Counter(v.status.value for v in verdicts).items()):
        print(f"{status:>7}: {count:,}")

    print("\n=== Accuracy per violation type ===")
    print(f"{'type':<22}{'precision':>10}{'recall':>9}{'f1':>7}")
    for vtype, s in score_verdicts(labeled, verdicts).items():
        print(f"{vtype.value:<22}{s.precision:>10.4f}{s.recall:>9.4f}{s.f1:>7.4f}")

    overall = call_level_score(labeled, verdicts)
    print(f"\nCall-level (FAIL vs any violation): "
          f"precision={overall.precision:.4f} recall={overall.recall:.4f}")

    sample = calls[: min(2000, len(calls))]
    lat = latency_percentiles(sample)
    print("\n=== Latency per call (1 core, microseconds) ===")
    print(f"p50={lat['p50']:.1f}  p95={lat['p95']:.1f}  p99={lat['p99']:.1f}")


if __name__ == "__main__":  # required on Windows for multiprocessing
    main()