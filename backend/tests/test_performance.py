import sqlite3
import time

from app.analytics.statistics import compute_statistical_summary
from app.connectors.sql_connectors import SQLAlchemyConnector


def test_query_throughput_and_analytics_performance(tmp_path):
    db_file = tmp_path / "perf.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE metrics (id INTEGER PRIMARY KEY, region TEXT, revenue REAL)")
    conn.executemany(
        "INSERT INTO metrics VALUES (?, ?, ?)",
        [(i, f"R{i % 5}", float(i * 10.5)) for i in range(1, 2001)],
    )
    conn.commit()
    conn.close()

    connector = SQLAlchemyConnector("perf-test", "sqlite", f"sqlite:///{db_file}")
    t0 = time.perf_counter()
    res = connector.execute_read_only("SELECT region, SUM(revenue) AS rev FROM metrics GROUP BY region", max_rows=100)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert res["row_count"] == 5
    assert elapsed_ms < 2000

    # Analytics statistical summary on 2000 rows should complete quickly
    raw_rows = connector.execute_read_only("SELECT id, region, revenue FROM metrics", max_rows=2000)["rows"]
    t1 = time.perf_counter()
    stats = compute_statistical_summary(raw_rows)
    stats_ms = (time.perf_counter() - t1) * 1000
    assert stats["row_count"] == 2000
    assert stats_ms < 2000
