"""Spider-style SQL pattern benchmark evaluation harness (pending dataset download)."""
from app.sql.generator import generate_sql_from_nl


def test_spider_benchmark_smoke():
    schema = [{"name": "singer", "columns": [{"name": "id", "type": "INT"}, {"name": "age", "type": "INT"}]}]
    res = generate_sql_from_nl("How many singers?", schema)
    assert "COUNT" in res.sql.upper()
