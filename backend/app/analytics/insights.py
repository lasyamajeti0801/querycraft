from typing import Any

from app.analytics.forecasting import detect_anomalies_and_trends, forecast_series
from app.analytics.statistics import compute_statistical_summary


def generate_business_insights(
    columns: list[str],
    rows: list[dict[str, Any]],
    question: str = "",
) -> dict[str, Any]:
    """Generate structured insights strictly separating observed data facts from AI interpretations."""
    stats = compute_statistical_summary(rows)
    anomaly_report = detect_anomalies_and_trends(rows)
    forecast_report = forecast_series(rows, metric_col=anomaly_report.get("metric"), horizon=3)

    observed_facts: list[str] = [
        f"Dataset contains {stats['row_count']} rows and {stats.get('column_count', len(columns))} columns.",
        f"Data completeness is {stats['data_quality']['completeness_pct']}% with {stats['data_quality']['missing_cells']} missing cells.",
    ]

    for metric, m_stats in list(stats["numeric_stats"].items())[:3]:
        observed_facts.append(
            f"Observed '{metric}': total={m_stats['sum']}, mean={m_stats['mean']}, min={m_stats['min']}, max={m_stats['max']}."
        )
        if m_stats.get("first_to_last_growth_pct") is not None:
            observed_facts.append(
                f"Observed first-to-last change for '{metric}': {m_stats['first_to_last_growth_pct']}%."
            )

    if anomaly_report["anomalies"]:
        observed_facts.append(
            f"Detected {len(anomaly_report['anomalies'])} statistical outlier(s) in '{anomaly_report['metric']}' (|z| >= 2.0)."
        )

    # AI-generated / heuristic interpretations & recommendations clearly tagged separately
    interpretations: list[str] = []
    recommendations: list[str] = []

    direction = anomaly_report["trend_direction"]
    metric_name = anomaly_report.get("metric")
    if metric_name and direction == "upward":
        interpretations.append(f"'{metric_name}' shows an upward trajectory (slope={anomaly_report['slope']}).")
        recommendations.append(f"Investigate top-performing segments driving '{metric_name}' growth to replicate success.")
    elif metric_name and direction == "downward":
        interpretations.append(f"'{metric_name}' shows a downward trajectory (slope={anomaly_report['slope']}).")
        recommendations.append(f"Audit recent operational changes impacting '{metric_name}' and set anomaly alerts.")
    else:
        interpretations.append("Metrics appear relatively stable across the observed result set.")
        recommendations.append("Segment results by time or category for deeper comparative variance analysis.")

    if stats["data_quality"]["missing_cells"] > 0:
        recommendations.append("Review upstream ETL pipelines to address missing values before executive reporting.")

    executive_summary = (
        f"Observed {stats['row_count']} records"
        + (f" for query '{question}'" if question else "")
        + f". Primary metric '{metric_name or 'N/A'}' exhibits a {direction} trend."
    )

    return {
        "executive_summary": executive_summary,
        "observed_data": observed_facts,
        "ai_interpretations": interpretations,
        "recommendations": recommendations,
        "statistics": stats,
        "anomalies": anomaly_report,
        "forecast": forecast_report,
    }
