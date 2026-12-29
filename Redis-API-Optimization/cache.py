"""Cache-aside logic with TTL, database fallback and local stampede protection."""
import json
import logging
import threading

from redis import Redis
from redis.exceptions import RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from config import CACHE_PREFIX, CACHE_TTL, REDIS_URL

logger = logging.getLogger(__name__)


def make_client(url=REDIS_URL):
    return Redis.from_url(url, decode_responses=True, socket_connect_timeout=0.5,
                          socket_timeout=0.5, retry=Retry(NoBackoff(), 0))


def key_for(product_id):
    return f"{CACHE_PREFIX}{product_id}"


class ProductCache:
    def __init__(self, client, ttl=CACHE_TTL):
        self.client = client
        self.ttl = ttl
        self.locks = [threading.Lock() for _ in range(64)]
        self.disabled = threading.Event()

    def lock_for(self, product_id):
        return self.locks[product_id % len(self.locks)]

    def get(self, product_id, fetch):
        """Return (product, source). MISS means one actual database read."""
        if self.disabled.is_set():
            return fetch(product_id), "BYPASS"
        try:
            cached = self.client.get(key_for(product_id))
            if cached is not None:
                return json.loads(cached), "HIT"
        except (RedisError, ValueError):
            logger.warning("Cache read failed; using database")
            return fetch(product_id), "BYPASS"

        # Double-check after acquiring the lock: only one local thread fills a cold key.
        with self.lock_for(product_id):
            if self.disabled.is_set():
                return fetch(product_id), "BYPASS"
            try:
                cached = self.client.get(key_for(product_id))
                if cached is not None:
                    return json.loads(cached), "HIT"
            except (RedisError, ValueError):
                return fetch(product_id), "BYPASS"

            product = fetch(product_id)
            if product is not None:
                try:
                    self.client.setex(key_for(product_id), self.ttl, json.dumps(product))
                except RedisError:
                    logger.warning("Cache write failed; response still comes from database")
            return product, "MISS"

    def invalidate(self, product_id):
        """Call while holding the same product lock after the database commits."""
        try:
            self.client.delete(key_for(product_id))
        except RedisError:
            # Do not resume serving potentially stale data when Redis reconnects.
            self.disabled.set()
            logger.error("Invalidation failed; cache disabled until application restart")
            return False
        return True
