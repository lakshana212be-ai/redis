"""SQLite source of truth for a synthetic product catalog."""
import sqlite3
import time
from contextlib import closing

from config import DB_PATH, DB_DELAY_MS


def initialize(path=DB_PATH):
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                sales INTEGER NOT NULL
            )
        """)
        conn.executemany(
            "INSERT OR IGNORE INTO products VALUES (?, ?, ?, ?)",
            [(i, f"Demo product {i}", round(99 + i * 3.25, 2), i * 7 % 1500)
             for i in range(1, 1001)],
        )
        conn.commit()


def get_product(product_id, path=DB_PATH, delay_ms=DB_DELAY_MS):
    # Simulates an expensive query or downstream service; not real production latency.
    time.sleep(delay_ms / 1000)
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT id, name, price, sales FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
    return dict(row) if row else None


def update_price(product_id, price, path=DB_PATH):
    with closing(sqlite3.connect(path)) as conn:
        cursor = conn.execute("UPDATE products SET price = ? WHERE id = ?", (price, product_id))
        conn.commit()
        return cursor.rowcount > 0


if __name__ == "__main__":
    initialize()
    print(f"Product database ready: {DB_PATH}")
