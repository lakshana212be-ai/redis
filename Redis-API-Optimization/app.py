"""Flask API and a small local demonstration page."""
import math
import time

from flask import Flask, jsonify, render_template, request
from redis.exceptions import RedisError

import database
from cache import ProductCache, make_client
from config import CACHE_TTL, DB_DELAY_MS, DB_PATH


def create_app(client=None, db_path=DB_PATH, delay_ms=DB_DELAY_MS, ttl=CACHE_TTL):
    app = Flask(__name__)
    database.initialize(db_path)
    cache = ProductCache(client if client is not None else make_client(), ttl)
    app.extensions["product_cache"] = cache

    def fetch(product_id):
        return database.get_product(product_id, db_path, delay_ms)

    def product_response(product, source, start):
        elapsed_ms = (time.perf_counter() - start) * 1000
        response = jsonify(product if product is not None else {"error": "Product not found"})
        response.status_code = 200 if product is not None else 404
        response.headers["X-Cache"] = source
        response.headers["X-Server-Time-Ms"] = f"{elapsed_ms:.3f}"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        return render_template("index.html", ttl=ttl, delay=delay_ms)

    @app.get("/health")
    def health():
        try:
            connected = bool(cache.client.ping())
        except RedisError:
            connected = False
        return jsonify(redis_connected=connected, cache_enabled=connected and not cache.disabled.is_set(),
                       cache_ttl_seconds=ttl, simulated_db_delay_ms=delay_ms)

    @app.get("/api/products/<int:product_id>/uncached")
    def uncached(product_id):
        start = time.perf_counter()
        return product_response(fetch(product_id), "UNCACHED", start)

    @app.get("/api/products/<int:product_id>")
    def cached(product_id):
        start = time.perf_counter()
        product, source = cache.get(product_id, fetch)
        return product_response(product, source, start)

    @app.put("/api/products/<int:product_id>")
    def change_price(product_id):
        body = request.get_json(silent=True)
        price = body.get("price") if isinstance(body, dict) else None
        if (isinstance(price, bool) or not isinstance(price, (int, float))
                or not 0 <= price <= 1_000_000 or not math.isfinite(price)):
            return jsonify(error="Provide a numeric price from 0 to 1000000"), 400
        with cache.lock_for(product_id):
            if not database.update_price(product_id, round(price, 2), db_path):
                return jsonify(error="Product not found"), 404
            invalidated = cache.invalidate(product_id)
        return jsonify(message="Price updated", cache_invalidated=invalidated)

    return app


if __name__ == "__main__":
    # Local development only: the write endpoint has no authentication.
    create_app().run(host="127.0.0.1", port=5000, debug=False, threaded=True)
