from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AIProviderConfigCreate(BaseModel):
    provider: str = Field(pattern="^(openai|gemini|ollama|fallback)$")
    model_name: str = Field(min_length=1, max_length=120)
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = Field(default=0.0, ge=0.0, le=1.0)


class AIProviderConfigResponse(BaseModel):
    id: str
    workspace_id: str
    provider: str
    model_name: str
    base_url: Optional[str] = None
    temperature: float
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AskAssistantRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    datasource_id: Optional[str] = None
    conversation_id: Optional[str] = None
    dialect: Optional[str] = None


class ConversationMessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    intent: Optional[str] = None
    generated_sql: Optional[str] = None
    explanation: Optional[str] = None
    confidence: Optional[float] = None
    clarification_needed: bool
    tokens_used: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    datasource_id: Optional[str] = None
    is_saved: bool
    created_at: datetime
    messages: list[ConversationMessageResponse] = []

    model_config = {"from_attributes": True}
