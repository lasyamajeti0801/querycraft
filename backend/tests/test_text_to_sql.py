from app.sql.corrector import correct_sql_from_error
from app.sql.explainer import explain_sql_query
from app.sql.generator import generate_sql_from_nl
from app.sql.transpiler import transpile_sql


SAMPLE_SCHEMA = [
    {
        "name": "orders",
        "columns": [
            {"name": "id", "type": "INTEGER"},
            {"name": "customer_id", "type": "INTEGER"},
            {"name": "region", "type": "TEXT"},
            {"name": "revenue", "type": "REAL"},
            {"name": "order_date", "type": "DATE"},
        ],
    },
    {
        "name": "customers",
        "columns": [
            {"name": "id", "type": "INTEGER"},
            {"name": "segment", "type": "TEXT"},
        ],
    },
]


def test_sql_patterns_join_cte_window_subquery_and_comparative():
    agg = generate_sql_from_nl("Total revenue by region", SAMPLE_SCHEMA)
    assert "GROUP BY" in agg.sql.upper()
    assert "SUM(" in agg.sql.upper()

    joined = generate_sql_from_nl("Revenue by customer segment join orders", SAMPLE_SCHEMA)
    assert "JOIN" in joined.sql.upper()

    ranked = generate_sql_from_nl("Top 5 region ranked by revenue", SAMPLE_SCHEMA)
    assert "DENSE_RANK" in ranked.sql.upper()
    assert "WITH" in ranked.sql.upper()

    subq = generate_sql_from_nl("Orders with revenue above average", SAMPLE_SCHEMA)
    assert "AVG(REVENUE)" in subq.sql.upper()

    comp = generate_sql_from_nl("Compare monthly revenue growth over time", SAMPLE_SCHEMA)
    assert "LAG(" in comp.sql.upper()


def test_transpile_explain_and_self_correction():
    tsql = transpile_sql("SELECT region, SUM(revenue) AS total FROM orders GROUP BY region LIMIT 10", "sqlite", "tsql")
    assert "TOP 10" in tsql.upper()

    explained = explain_sql_query("WITH cte AS (SELECT id FROM orders) SELECT * FROM cte LIMIT 5")
    assert "Common Table Expression" in explained["summary"]

    fixed, notes = correct_sql_from_error("```sql\nSELECT TOP 5 id FROM orders\n```", "syntax error", "sqlite")
    assert "LIMIT 5" in fixed.upper()
    assert "Removed markdown" in notes
