from app.analytics.chart_recommender import recommend_visualizations
from app.analytics.forecasting import detect_anomalies_and_trends, forecast_series
from app.analytics.insights import generate_business_insights
from app.analytics.statistics import build_pivot_table


def test_chart_recommendation_and_pivot():
    rows = [
        {"month": "2026-01", "region": "NA", "revenue": 1000},
        {"month": "2026-02", "region": "NA", "revenue": 1200},
        {"month": "2026-02", "region": "EU", "revenue": 800},
    ]
    recs = recommend_visualizations(["month", "region", "revenue"], rows)
    types = {r["chart_type"] for r in recs}
    assert "line" in types
    assert "bar" in types

    piv = build_pivot_table(rows, "month", "region", "revenue")
    assert "NA" in piv["columns"]
    assert len(piv["rows"]) == 2


def test_anomaly_forecast_and_observed_vs_ai_separation():
    rows = [
        {"month": "2026-01", "revenue": 100},
        {"month": "2026-02", "revenue": 110},
        {"month": "2026-03", "revenue": 120},
        {"month": "2026-04", "revenue": 130},
        {"month": "2026-05", "revenue": 140},
        {"month": "2026-06", "revenue": 900},
    ]
    anom = detect_anomalies_and_trends(rows, "revenue")
    assert len(anom["anomalies"]) >= 1
    assert anom["trend_direction"] == "upward"

    fc = forecast_series(rows, "revenue", horizon=3)
    assert len(fc["forecast"]) == 3

    insights = generate_business_insights(["month", "revenue"], rows, "Monthly revenue")
    assert len(insights["observed_data"]) >= 3
    assert len(insights["ai_interpretations"]) >= 1
    assert len(insights["recommendations"]) >= 1
