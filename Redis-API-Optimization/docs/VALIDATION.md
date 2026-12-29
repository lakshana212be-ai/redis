# Build validation

The project was validated before delivery in a Linux execution environment using Python 3.12, Flask, and real Redis 6.2.14.

- Nine functional regression tests passed (using a Redis test double for application behavior).
- HTTP health endpoint confirmed Redis connectivity.
- Manual HTTP requests verified UNCACHED → MISS → HIT and returned identical product JSON.
- The full benchmark completed 2,100 measured HTTP requests (1,000 uncached, 1,000 warm-cache, and 100 cold-cache).
- The graph generator produced a readable PNG from the benchmark summary.

This validates the project machinery on the preparation machine, not the student's computer or production DBERT infrastructure. Windows/WSL setup has not been executed in that environment. The submission results folder is intentionally empty until the student runs the benchmark. The 40 ms simulated workload is intentionally disclosed in the code and article.
