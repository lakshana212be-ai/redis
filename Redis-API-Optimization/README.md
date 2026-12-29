# Redis API Optimization Lab

An original educational Python project for the DBERT Redis-caching task. The Flask application compares the same SQLite product data with and without Redis cache-aside. It also includes a demo dashboard, reproducible benchmark, comparison chart generator, and functional regression tests.

**Important:** This is a local demonstration, not DBERT's production repository. The default database workload includes a deliberately simulated 40 ms delay. No performance improvement is guaranteed. The results directory is initially empty because you must run the benchmark yourself.

## Quick start (Windows 10/11, VS Code)

### 1. Extract
Extract the ZIP. Open the `Redis-API-Optimization` folder in VS Code using File > Open Folder. Open Terminal > New Terminal.

### 2. Install Python
If `python --version` and `py --version` fail, install Python 3.12 from https://www.python.org/downloads/ and enable **Add Python to PATH** during setup. Restart VS Code and verify:

```powershell
python --version
```

### 3. Set up the packages
In the project folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands do not require changing PowerShell execution policy.

### 4. Start Redis
Choose ONE option.

**Option A: Docker Desktop (if you already have Docker working).**

In another VS Code terminal, from the project folder:

```powershell
docker compose up -d
docker compose exec redis redis-cli ping
```

You should see `PONG`. The included Compose file binds Redis only to localhost. Do not publish its port to the internet.

**Option B: WSL Ubuntu (no Docker required).**

If WSL is not installed, run `wsl --install -d Ubuntu` in an administrator PowerShell and restart if requested. Open Ubuntu and run:

```bash
sudo apt update
sudo apt install -y redis-server python3 python3-pip python3-venv
sudo service redis-server start
redis-cli ping
```

Use a WSL terminal for *all* subsequent project commands to avoid Windows-to-WSL networking differences. In Ubuntu, navigate to your extracted project folder under `/mnt/c/Users/<your-Windows-user>/...` or copy the project into your Ubuntu home directory. Create a Linux virtual environment:

```bash
python3 -m venv .venv-linux
source .venv-linux/bin/activate
python -m pip install -r requirements.txt
python app.py
```

For additional WSL terminals, navigate to the project folder and run `source .venv-linux/bin/activate` before the commands below. Use `python` in place of `.\.venv\Scripts\python.exe`. Add `.venv-linux/` to your local ignores if needed (already included in this project).

### 5. Run the app
With Redis running, use a regular project terminal:

```powershell
.\.venv\Scripts\python.exe app.py
```

Keep that terminal open. The database is seeded automatically with 1,000 synthetic products.

Open these addresses in your browser:

- http://127.0.0.1:5000/ — interactive demo
- http://127.0.0.1:5000/health — confirm Redis connected and cache enabled
- http://127.0.0.1:5000/api/products/1/uncached — always reads the database
- http://127.0.0.1:5000/api/products/1 — uses Redis

On the demo, use a product not already cached; click **Request without cache**, then **Request with Redis** twice. The last two requests should show MISS then HIT if completed within the TTL. Values depend on your machine. The browser demo is not the formal benchmark.

### 6. Run functional tests
Open a second terminal in the same folder:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use an in-memory Redis test double to verify behavior; the HTTP benchmark uses real Redis.

### 7. Generate actual benchmark results
With the app and Redis running, in the second terminal:

```powershell
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe visualize.py
```

The benchmark defaults to 1,000 uncached, 1,000 warm-cache and 100 forced cold-cache requests. Expect roughly a minute or more; avoid other traffic while testing. For a quick smoke test, use `benchmark.py --requests 30 --cold-requests 10`. Then rerun the full benchmark for submission.

Generated files:
- `results/benchmark.csv` — individual request timings
- `results/summary.csv` — mean, P50, P95, P99, hit rate and inferred database reads
- `results/benchmark_report.json` — workload settings, timestamp and measured percentage reductions
- `results/comparison.png` — chart of mean/P95/P99

The benchmark makes identical uncached and warm requests for the same product, validates their payloads, excludes warm-up calls, and forces cold misses by deleting only individual demo keys before timing. It uses a single HTTP client and sequential requests; nearest-rank percentiles. It does not measure production scalability. The database read count is inferred from response source headers rather than an independent database instrumentation counter. It checks warm hit rate (default at least 95%). To guard future P95 regression, use `--max-hit-p95-ms VALUE` with an agreed, measured environment-specific budget.

### 8. Optional: compare without the simulated workload
Stop Flask with Ctrl+C, then start it with the delay set to zero:

```powershell
$env:DB_DELAY_MS = "0"
.\.venv\Scripts\python.exe app.py
```

In WSL use `DB_DELAY_MS=0 python app.py`. Back up your first results before rerunning because files in results/ will be overwritten. For local SQLite indexed reads, Redis may not improve latency. Report that honestly.

### 9. Stop the demo
Stop Flask with Ctrl+C. If using Docker, run `docker compose down`; if using WSL, stop Redis with `sudo service redis-server stop` when no longer needed.

## How it works

```text
Client -> Flask API -> Redis GET
                         | HIT -> return JSON
                         | MISS
                         v
                      SQLite -> Redis SETEX (TTL) -> return JSON
Update -> SQLite commit -> Redis DELETE
```

A cache hit avoids a database read. On a miss, the app fetches the database record and stores it in Redis for 60 seconds. Updates commit the data before invalidating its cache key. If Redis is unavailable, reads fall back to SQLite. A local per-key-striped lock and double-check reduce stampedes within a single application process. If invalidation fails, caching is disabled for the life of the process. Before restarting after such a failure, wait for stale keys to expire or delete the affected demo key from Redis; otherwise it may still be stale.

**Limitations:** The project runs one Flask process and is bound to localhost. It does not have authentication, distributed locking, cross-worker invalidation guarantees, load testing, or production monitoring. It is not appropriate to deploy the unauthenticated write endpoint on a public network.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| REDIS_URL | redis://127.0.0.1:6379/0 | Redis address |
| CACHE_TTL | 60 | TTL in seconds |
| DB_DELAY_MS | 40 | Simulated workload in ms |
| DB_PATH | products.sqlite3 | Database file |

Use the same Redis URL in the app and benchmark terminal. Keep real secrets out of version control.

## API

| Method and path | Function |
|---|---|
| GET /health | Redis accessibility and settings |
| GET /api/products/1/uncached | Read SQLite directly |
| GET /api/products/1 | Cache-aside lookup |
| PUT /api/products/1 | Update price and invalidate cached data |

Try the update from PowerShell while the Flask server runs:

```powershell
Invoke-RestMethod -Method Put -Uri http://127.0.0.1:5000/api/products/1 -ContentType 'application/json' -Body '{"price":199.99}'
```

Another cached GET should show a MISS with the updated price, followed by a HIT. Use the dashboard to see X-Cache and response timings.

## Troubleshooting

- **Python not found:** install Python, enable PATH, reopen VS Code.
- **ModuleNotFoundError:** run pip with the same virtual environment Python used to run app.py.
- **Redis unavailable:** restart Redis and confirm PONG, and check /health. A cached endpoint can return BYPASS when unavailable, but a valid benchmark requires Redis.
- **Port in use:** stop the other local server using port 5000 or Redis using port 6379. The benchmark expects Flask on port 5000.
- **Unexpected MISS:** the TTL may have expired, the key may have been updated, or another test may be running. Inspect /health and run the benchmark alone.
- **No PNG:** first run benchmark.py, then visualize.py.

## Submission

Read [docs/SUBMISSION_GUIDE.md](docs/SUBMISSION_GUIDE.md), complete the [article draft](docs/article.md) using your own measured results, and follow your actual DBERT assignment instructions. If AI assistance is restricted, use this as learning material and implement your own version instead.
