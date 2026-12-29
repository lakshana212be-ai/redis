from benchmark import percentile, summarize


def test_nearest_rank():
    assert percentile(list(range(1, 101)), 95) == 95
    assert percentile(list(range(1, 101)), 99) == 99


def test_summary():
    rows = [
        {"group": "warm", "http_ms": 1, "source": "HIT", "db_reads": 0},
        {"group": "warm", "http_ms": 3, "source": "MISS", "db_reads": 1},
    ]
    stats = summarize(rows, "warm")
    assert stats["mean_ms"] == 2
    assert stats["p95_ms"] == 3
    assert stats["hit_rate_pct"] == 50
    assert stats["db_reads"] == 1
