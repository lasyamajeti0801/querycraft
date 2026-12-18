from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.analytics.chart_recommender import recommend_visualizations
from app.analytics.insights import generate_business_insights
from app.analytics.statistics import build_pivot_table
from app.core.tenant import TenantContext, get_tenant_context

router = APIRouter(prefix="/analytics", tags=["Analytics & AI Insights"])


class AnalyticsAnalyzeRequest(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]
    question: str = ""


class PivotRequest(BaseModel):
    rows: list[dict[str, Any]]
    index_col: str
    columns_col: str
    value_col: str


@router.post("/analyze")
def analyze_results(
    payload: AnalyticsAnalyzeRequest,
    _tenant: TenantContext = Depends(get_tenant_context),
):
    """Recommend visualizations and generate observed-vs-AI business insights for query results."""
    recommendations = recommend_visualizations(payload.columns, payload.rows)
    insights = generate_business_insights(payload.columns, payload.rows, payload.question)
    return {
        "chart_recommendations": recommendations,
        "insights": insights,
    }


@router.post("/pivot")
def create_pivot(payload: PivotRequest, _tenant: TenantContext = Depends(get_tenant_context)):
    """Transform query result rows into a cross-tabulated pivot table."""
    return build_pivot_table(payload.rows, payload.index_col, payload.columns_col, payload.value_col)
