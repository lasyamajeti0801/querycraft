from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class ExecuteQueryRequest(BaseModel):
    datasource_id: str
    sql: str = Field(min_length=1)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=500)
    use_cache: bool = True


class ExplainPlanRequest(BaseModel):
    datasource_id: str
    sql: str = Field(min_length=1)


class QueryExecutionResponse(BaseModel):
    id: str
    datasource_id: str
    sql_text: str
    normalized_sql: Optional[str] = None
    status: str
    row_count: int
    column_count: int
    execution_ms: float
    cache_hit: bool
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ExecuteQueryResponse(BaseModel):
    execution: QueryExecutionResponse
    columns: list[str]
    pagination: dict[str, Any]
    masked_columns: list[str]
