from typing import Optional

from pydantic import BaseModel, Field


class GenerateSQLRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    datasource_id: Optional[str] = None
    target_dialect: str = "sqlite"
    limit: Optional[int] = Field(default=None, ge=1, le=10000)


class TranspileSQLRequest(BaseModel):
    sql: str = Field(min_length=1)
    source_dialect: str = "sqlite"
    target_dialect: str = "postgres"


class ExplainSQLRequest(BaseModel):
    sql: str = Field(min_length=1)
    dialect: str = "sqlite"


class CorrectSQLRequest(BaseModel):
    sql: str = Field(min_length=1)
    error_message: str = ""
    dialect: str = "sqlite"
