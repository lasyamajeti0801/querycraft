from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class WidgetCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    chart_type: str = "bar"
    datasource_id: Optional[str] = None
    sql_text: str = Field(min_length=1)
    grid_x: int = 0
    grid_y: int = 0
    grid_w: int = Field(default=6, ge=2, le=12)
    grid_h: int = Field(default=4, ge=2, le=12)


class WidgetUpdate(BaseModel):
    title: Optional[str] = None
    chart_type: Optional[str] = None
    grid_x: Optional[int] = None
    grid_y: Optional[int] = None
    grid_w: Optional[int] = Field(default=None, ge=2, le=12)
    grid_h: Optional[int] = Field(default=None, ge=2, le=12)


class WidgetResponse(BaseModel):
    id: str
    dashboard_id: str
    title: str
    chart_type: str
    datasource_id: Optional[str] = None
    sql_text: str
    grid_x: int
    grid_y: int
    grid_w: int
    grid_h: int

    model_config = {"from_attributes": True}


class DashboardCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: Optional[str] = None
    auto_refresh_seconds: int = Field(default=0, ge=0, le=3600)
    filters_json: Optional[str] = None


class DashboardUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    auto_refresh_seconds: Optional[int] = Field(default=None, ge=0, le=3600)
    filters_json: Optional[str] = None
    is_shared: Optional[bool] = None


class DashboardShareRequest(BaseModel):
    user_id: str
    permission: str = Field(default="view", pattern="^(view|edit)$")


class DashboardResponse(BaseModel):
    id: str
    workspace_id: str
    owner_id: str
    name: str
    description: Optional[str] = None
    template_key: Optional[str] = None
    auto_refresh_seconds: int
    filters_json: Optional[str] = None
    is_shared: bool
    created_at: datetime
    widgets: list[WidgetResponse] = []

    model_config = {"from_attributes": True}
