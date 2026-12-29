"""Measure actual HTTP response times; run only against your local demo."""
import argparse
import csv
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from cache import key_for, make_client
from config import ROOT

BASE = "http://127.0.0.1:5000"
RESULTS = ROOT / "results"


def percentile(values, p):
    return sorted(values)[math.ceil(len(values) * p / 100) - 1]


def measure(session, route, group, iteration):
    start = time.perf_counter()
    response = session.get(BASE + route, timeout=10)
    data = response.json()
    elapsed = (time.perf_counter() - start) * 1000
    response.raise_for_status()
    source = response.headers.get("X-Cache", "UNKNOWN")
    if source not in ("HIT", "MISS", "UNCACHED", "BYPASS"):
        raise RuntimeError(f"Unexpected API response: {source}")
    return {
        "group": group, "iteration": iteration, "product_id": data["id"],
        "http_ms": round(elapsed, 4), "server_ms": float(response.headers["X-Server-Time-Ms"]),
        "source": source, "db_reads": int(source != "HIT"),
    }, data


def summarize(rows, name):
    selected = [r for r in rows if r["group"] == name]
    times = [r["http_ms"] for r in selected]
    hits = sum(r["source"] == "HIT" for r in selected)
    return {
        "group": name, "requests": len(times), "mean_ms": round(statistics.mean(times), 4),
        "p50_ms": round(percentile(times, 50), 4), "p95_ms": round(percentile(times, 95), 4),
        "p99_ms": round(percentile(times, 99), 4), "cache_hits": hits,
        "hit_rate_pct": round(hits / len(times) * 100, 2),
        "db_reads": sum(r["db_reads"] for r in selected),
    }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=1000, help="Number of uncached and warm requests each")
    parser.add_argument("--cold-requests", type=int, default=100)
    parser.add_argument("--min-hit-rate", type=float, default=95)
    parser.add_argument("--max-hit-p95-ms", type=float, default=None,
                        help="Optional regression budget for warm P95 latency")
    args = parser.parse_args()
    if min(args.requests, args.cold_requests) < 1 or args.cold_requests > 1000:
        parser.error("Use positive counts and at most 1000 cold requests")
    if not 0 <= args.min_hit_rate <= 100:
        parser.error("Hit rate must be between 0 and 100")

    client = make_client()
    if not client.ping():
        raise RuntimeError("Redis is unavailable")
    rows = []
    with requests.Session() as session:
        health = session.get(BASE + "/health", timeout=10)
        health.raise_for_status()
        metadata = health.json()
        if not metadata["cache_enabled"]:
            raise RuntimeError("Redis cache must be enabled before benchmarking")
        print("Measuring uncached requests, then warm cache, then cold cache.")
        route = "/api/products/1"
        _, expected = measure(session, route + "/uncached", "warmup", 0)
        for i in range(1, args.requests + 1):
            row, data = measure(session, route + "/uncached", "uncached", i)
            if data != expected or row["source"] != "UNCACHED":
                raise RuntimeError("Baseline returned inconsistent product data")
            rows.append(row)

        client.delete(key_for(1))
        _, data = measure(session, route, "warmup", 0)
        if data != expected:
            raise RuntimeError("Cached and uncached product data differ")
        for i in range(1, args.requests + 1):
            row, data = measure(session, route, "warm", i)
            if data != expected:
                raise RuntimeError("Warm cache returned inconsistent product data")
            rows.append(row)

        for i in range(1, args.cold_requests + 1):
            product_id = i
            # Delete only this application's key; never flush a shared Redis database.
            client.delete(key_for(product_id))
            row, _ = measure(session, f"/api/products/{product_id}", "cold", i)
            if row["source"] != "MISS":
                raise RuntimeError(f"Expected cold MISS; got {row['source']}")
            rows.append(row)

    summary = [summarize(rows, name) for name in ("uncached", "warm", "cold")]
    base, warm, _ = summary
    improvement = (1 - warm["mean_ms"] / base["mean_ms"]) * 100
    RESULTS.mkdir(exist_ok=True)
    write_csv(RESULTS / "benchmark.csv", rows)
    write_csv(RESULTS / "summary.csv", summary)
    report = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": metadata, "method": "Sequential localhost HTTP requests; nearest-rank percentiles",
        "mean_reduction_pct": round(improvement, 2),
        "p95_reduction_pct": round((1 - warm["p95_ms"] / base["p95_ms"]) * 100, 2),
        "p99_reduction_pct": round((1 - warm["p99_ms"] / base["p99_ms"]) * 100, 2),
        "summary": summary,
    }
    (RESULTS / "benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nGroup        Mean(ms)    P95(ms)    P99(ms)    Hit rate    DB reads")
    for s in summary:
        print(f"{s['group']:<12} {s['mean_ms']:>8.3f} {s['p95_ms']:>10.3f} {s['p99_ms']:>10.3f}"
              f" {s['hit_rate_pct']:>8.2f}% {s['db_reads']:>10}")
    print(f"\nMeasured mean reduction: {improvement:.2f}%")
    print(f"Files written to {RESULTS}")
    if warm["hit_rate_pct"] < args.min_hit_rate:
        raise SystemExit("Regression check failed: warm hit rate below configured threshold")
    if args.max_hit_p95_ms is not None and warm["p95_ms"] > args.max_hit_p95_ms:
        raise SystemExit("Regression check failed: warm-cache P95 exceeds configured budget")


if __name__ == "__main__":
    main()
