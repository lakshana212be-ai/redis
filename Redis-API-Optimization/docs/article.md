# Measuring API Latency with Redis Cache-Aside in Python

**Author:** [Your name]  
**Repository:** [Your repository URL]

> Draft for you to revise. Replace bracketed placeholders after running the experiment. The sample catalog and default simulated delay are intentionally educational. Do not represent them as DBERT production data.

## Introduction

API performance is not just about returning the correct response. It also matters how much work the server must repeat to deliver it. An endpoint may repeatedly query the same records even when those records change infrequently. Under a read-heavy workload, this repetition increases response time and consumes database resources.

Redis offers an alternative: keep frequently requested data in an in-memory store for a limited time. This project investigates the cache-aside pattern by comparing two Flask endpoints that return identical product records from a synthetic catalog.

## Establishing a baseline

Before enabling the cache, I defined a direct SQLite endpoint and a Redis-aware endpoint with matching response payloads. The demo can apply a configurable 40 ms simulated database/service delay to illustrate a slow upstream workload. This is intentional and is not a measured production query duration.

For the experiment, I used [computer and operating system], Python [version], Redis [version], and a [actual DB_DELAY_MS] ms simulated delay. The cache TTL was [actual TTL] seconds. The benchmark performs sequential HTTP requests to the local Flask server, excludes warm-up calls, and records client elapsed time, server timing and cache source for each successful request.

## Cache-aside design

When the cached endpoint receives a request, it first searches Redis using the product ID as part of the cache key. If the key exists, the stored JSON can be returned without querying SQLite. Otherwise, the application reads SQLite, serializes the result, and stores it in Redis with a TTL. Future requests can reuse it.

The basic flow is:

```text
Request -> Look up product key in Redis
               | hit -> return cached JSON
               | miss -> query SQLite -> SETEX key -> return JSON
```

The implementation distinguishes HIT, MISS, UNCACHED and BYPASS in the X-Cache response header. This makes the caching behavior independently observable. If Redis is unreachable, the application falls back to the source database.

## Invalidation and concurrency

A long cache lifetime benefits hit rate but increases the chance of outdated data. A short lifetime improves freshness at the cost of more database work. In this demo, price updates commit to SQLite before deleting the corresponding cache entry, allowing subsequent reads to repopulate the correct value.

Another concern is the thundering herd: multiple simultaneous requests can see a missing key and attempt to regenerate it. A local striped mutex and a second cache lookup inside the critical section prevent duplicate fills within one Flask process. This does not solve distributed stampedes across independent workers. A production design would need carefully managed distributed coordination, bounded lock lifetimes, jittered expiration and monitoring.

Redis failure during ordinary reads triggers database fallback. Failed write invalidation disables caching for the remainder of the process to reduce stale-read risk. TTL and operational recovery are still necessary. This demonstration does not claim strong consistency in a distributed production system.

## Reproducible experiment

The benchmark runs three workloads:

1. Direct reads with Redis bypassed.
2. Repeated requests to the same product after cache warm-up.
3. Cold reads with only the relevant demonstration key deleted before each timed request.

All timed HTTP requests are recorded in benchmark.csv. The summary calculates the arithmetic mean and nearest-rank P95 and P99. Cache hit rate is the share of HIT responses. Database reads are inferred from the source header, which reflects the endpoint's code paths.

Run:

```bash
python benchmark.py
python visualize.py
python -m pytest -q
```

## Results

Replace all values below from results/summary.csv and results/benchmark_report.json.

| Workload | Requests | Mean (ms) | P95 (ms) | P99 (ms) | Hit rate | Inferred DB reads |
|---|---:|---:|---:|---:|---:|---:|
| Uncached | [count] | [mean] | [P95] | [P99] | [rate] | [reads] |
| Warm Redis | [count] | [mean] | [P95] | [P99] | [rate] | [reads] |
| Cold Redis | [count] | [mean] | [P95] | [P99] | [rate] | [reads] |

Mean latency reduction = (uncached mean − warm mean) / uncached mean × 100.

- Measured mean reduction: [percentage]
- P95 reduction: [percentage]
- P99 reduction: [percentage]

![Benchmark comparison](../results/comparison.png)

[Describe what your actual graph shows. Discuss cache misses, any unexpected results, and whether you observed meaningful improvement. If improvement was small or negative, explain that too.]

## Regression testing and limitations

The test suite checks matching payloads, miss-to-hit behavior, expiration logic, update invalidation, fallback during outages, invalid input, invalidation failure and concurrent cold requests. These tests use a simulated Redis client; the benchmark connects to real Redis. The benchmark can also assert a minimum warm-cache hit rate and an optional environment-specific P95 threshold.

The experiment is limited to synthetic records, sequential requests and a single local process. Indexed SQLite queries may be quite fast without a simulated workload; Redis network and serialization overhead could outweigh the benefit in that situation. The project does not establish production throughput, scalability or DBERT-specific performance.

## Conclusion

Cache-aside can reduce repeated database work for workloads dominated by frequently read, relatively stable data. Its benefit depends on cache hit rate, underlying query cost, and the operational cost of maintaining consistency. A useful engineering approach is to measure before and after rather than assume that an in-memory cache will always improve performance.

[Add a short paragraph in your own words about what you implemented, tested and learned.]

## References and disclosure

- Task reference: https://dbert.in/blog/reducing-api-response-time-by-90-with-redis-caching
- Redis documentation: https://redis.io/docs/
- Flask documentation: https://flask.palletsprojects.com/
- Experiment repository: [your repository URL]

Disclosure: [Describe your actual affiliation, implementation contribution, AI assistance if applicable, and who measured the results. This is an independent local learning experiment, not a claim about DBERT's production systems.]
