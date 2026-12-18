from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class DataSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    db_type: str = Field(pattern="^(postgresql|mysql|sqlite|mssql)$")
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    connection_uri: Optional[str] = None


class DataSourceResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    db_type: str
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    read_only_enforced: bool
    health_status: str
    last_checked_at: Optional[datetime] = None
    last_error: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    table_name: str
    source_format: str
    current_version: int
    row_count: int
    column_count: int
    datasource_id: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetVersionResponse(BaseModel):
    id: str
    dataset_id: str
    version_number: int
    row_count: int
    column_count: int
    profile: dict[str, Any]
    created_at: datetime
