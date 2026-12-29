"""Functional regression tests; a simulated Redis client makes these portable."""
import time
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from redis.exceptions import ConnectionError
from app import create_app
from cache import key_for


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.down = False

    def check(self):
        if self.down:
            raise ConnectionError("simulated outage")

    def ping(self):
        self.check()
        return True

    def get(self, key):
        self.check()
        value = self.values.get(key)
        if value and value[1] > time.monotonic():
            return value[0]
        return None

    def setex(self, key, ttl, value):
        self.check()
        self.values[key] = (value, time.monotonic() + ttl)

    def delete(self, key):
        self.check()
        self.values.pop(key, None)


@pytest.fixture()
def demo(tmp_path):
    fake = FakeRedis()
    app = create_app(fake, tmp_path / "test.sqlite3", delay_ms=0, ttl=1)
    return app, fake


def test_miss_then_hit_and_baseline_same_data(demo):
    app, _ = demo
    with app.test_client() as client:
        baseline = client.get("/api/products/1/uncached")
        miss = client.get("/api/products/1")
        hit = client.get("/api/products/1")
        assert [r.headers["X-Cache"] for r in (baseline, miss, hit)] == ["UNCACHED", "MISS", "HIT"]
        assert baseline.json == miss.json == hit.json


def test_ttl_expiration(demo):
    app, fake = demo
    with app.test_client() as client:
        client.get("/api/products/2")
        value, _ = fake.values[key_for(2)]
        fake.values[key_for(2)] = (value, time.monotonic() - 1)
        assert client.get("/api/products/2").headers["X-Cache"] == "MISS"


def test_update_invalidates(demo):
    app, _ = demo
    with app.test_client() as client:
        assert client.get("/api/products/3").status_code == 200
        assert client.put("/api/products/3", json={"price": 222.5}).json["cache_invalidated"]
        response = client.get("/api/products/3")
        assert response.headers["X-Cache"] == "MISS"
        assert response.json["price"] == 222.5
        assert client.get("/api/products/3").headers["X-Cache"] == "HIT"


def test_outage_falls_back(demo):
    app, fake = demo
    fake.down = True
    with app.test_client() as client:
        response = client.get("/api/products/4")
        assert response.status_code == 200 and response.headers["X-Cache"] == "BYPASS"
        assert not client.get("/health").json["redis_connected"]


def test_failed_invalidation_disables_cache(demo):
    app, fake = demo
    with app.test_client() as client:
        client.get("/api/products/5")
        fake.down = True
        assert not client.put("/api/products/5", json={"price": 555}).json["cache_invalidated"]
        fake.down = False
        updated = client.get("/api/products/5")
        assert updated.headers["X-Cache"] == "BYPASS"
        assert updated.json["price"] == 555


def test_invalid_input_and_unknown_product(demo):
    app, _ = demo
    with app.test_client() as client:
        assert client.get("/api/products/9999").status_code == 404
        assert client.put("/api/products/1", json={"price": -1}).status_code == 400
        assert client.put("/api/products/1", json={"price": True}).status_code == 400


def test_concurrent_cold_requests(demo):
    app, _ = demo
    barrier = threading.Barrier(8)

    def request_product(_):
        with app.test_client() as client:
            barrier.wait(timeout=5)
            return client.get("/api/products/10").headers["X-Cache"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        sources = list(pool.map(request_product, range(8)))
    assert sources.count("MISS") == 1
    assert sources.count("HIT") == 7
