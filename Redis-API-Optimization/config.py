"""Local settings; credentials, if needed, must be supplied via environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DB_PATH", str(ROOT / "products.sqlite3")))
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
CACHE_TTL = int(os.getenv("CACHE_TTL", "60"))
DB_DELAY_MS = float(os.getenv("DB_DELAY_MS", "40"))
CACHE_PREFIX = "redis-api-demo:v1:product:"

if CACHE_TTL <= 0 or DB_DELAY_MS < 0:
    raise ValueError("CACHE_TTL must be positive and DB_DELAY_MS non-negative")
