import json
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.confidence import compute_query_confidence, generate_suggested_questions
from app.ai.conversation_manager import build_conversation_context, resolve_followup_question
from app.ai.nlp_engine import interpret_natural_language
from app.ai.prompt_guard import inspect_prompt_safety
from app.ai.providers import MultiProviderAIGateway
from app.ai.schema_linker import link_schema_to_question
from app.core.crypto import decrypt_secret, encrypt_secret
from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.conversation import AIProviderConfig, Conversation, ConversationMessage
from app.models.datasource import DataSource
from app.schemas.assistant import (
    AIProviderConfigCreate,
    AIProviderConfigResponse,
    AskAssistantRequest,
    ConversationResponse,
)
from app.services.schema_service import discover_and_cache_schema

router = APIRouter(prefix="/assistant", tags=["Conversational AI Assistant"])


def _synthesize_sql_preview(question: str, linked_tables: list[dict[str, Any]], interpretation) -> tuple[str, str]:
    """Produce a safe SQL preview from linked schema and NL interpretation (enhanced in Text-to-SQL module)."""
    if not linked_tables:
        return "SELECT 1 AS status;", "No connected table schema found; generated diagnostic query."

    table = linked_tables[0]
    t_name = table["name"]
    cols = table.get("columns", [])
    col_names = [c["name"] for c in cols]
    numeric_cols = [c["name"] for c in cols if any(k in c["type"].lower() for k in ("int", "real", "float", "num", "dec"))]
    dim_cols = [c["name"] for c in cols if c["name"] not in numeric_cols and c["name"] != "id"]

    limit = interpretation.limit or 100
    if interpretation.intent in {"aggregation", "ranking", "trend", "comparison"} and numeric_cols and dim_cols:
        metric = next((c for c in numeric_cols if c.lower() in question.lower()), numeric_cols[0])
        dim = next((c for c in dim_cols if c.lower() in question.lower()), dim_cols[0])
        sql = (
            f"SELECT {dim}, SUM({metric}) AS total_{metric}\n"
            f"FROM {t_name}\n"
            f"GROUP BY {dim}\n"
            f"ORDER BY total_{metric} DESC\n"
            f"LIMIT {limit};"
        )
        explanation = f"Aggregates SUM({metric}) grouped by {dim} from {t_name}, ordered descending."
        return sql, explanation

    selected_cols = ", ".join(col_names[:6]) if col_names else "*"
    sql = f"SELECT {selected_cols}\nFROM {t_name}\nLIMIT {limit};"
    explanation = f"Retrieves up to {limit} rows from {t_name}."
    return sql, explanation


@router.post("/providers", response_model=AIProviderConfigResponse, status_code=201)
def configure_ai_provider(
    payload: AIProviderConfigCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Configure OpenAI, Gemini, Ollama, or fallback AI provider for the workspace."""
    existing = db.scalars(
        select(AIProviderConfig).where(AIProviderConfig.workspace_id == tenant.workspace.id)
    ).all()
    for cfg in existing:
        cfg.is_active = False

    cfg = AIProviderConfig(
        workspace_id=tenant.workspace.id,
        provider=payload.provider,
        model_name=payload.model_name,
        encrypted_api_key=encrypt_secret(payload.api_key or ""),
        base_url=payload.base_url,
        temperature=payload.temperature,
        is_active=True,
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


@router.get("/providers", response_model=list[AIProviderConfigResponse])
def list_ai_providers(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List AI provider configurations for the active workspace."""
    return list(
        db.scalars(select(AIProviderConfig).where(AIProviderConfig.workspace_id == tenant.workspace.id)).all()
    )


@router.get("/suggestions")
def get_suggestions(
    datasource_id: str | None = None,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Return suggested natural language questions for a data source."""
    tables: list[dict] = []
    if datasource_id:
        ds = db.scalar(
            select(DataSource).where(DataSource.id == datasource_id, DataSource.workspace_id == tenant.workspace.id)
        )
        if ds:
            try:
                tables = discover_and_cache_schema(db, ds)
            except Exception:
                tables = []
    return {"suggestions": generate_suggested_questions(tables)}


def _process_assistant_turn(db: Session, tenant: TenantContext, payload: AskAssistantRequest) -> dict:
    safety = inspect_prompt_safety(payload.question)
    if not safety.safe:
        raise HTTPException(status_code=400, detail=safety.reason)

    if payload.conversation_id:
        conv = db.scalar(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.workspace_id == tenant.workspace.id,
            )
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conv = Conversation(
            workspace_id=tenant.workspace.id,
            user_id=tenant.user.id,
            datasource_id=payload.datasource_id,
            title=safety.sanitized_text[:80],
        )
        db.add(conv)
        db.flush()

    turn_ctx = build_conversation_context(db, conv.id)
    resolved_q = resolve_followup_question(safety.sanitized_text, turn_ctx)

    schema_tables: list[dict] = []
    ds_id = payload.datasource_id or conv.datasource_id
    if ds_id:
        ds = db.scalar(select(DataSource).where(DataSource.id == ds_id, DataSource.workspace_id == tenant.workspace.id))
        if ds:
            try:
                schema_tables = discover_and_cache_schema(db, ds)
            except Exception:
                schema_tables = []

    interp = interpret_natural_language(resolved_q, [t["name"] for t in schema_tables])
    linked = link_schema_to_question(resolved_q, schema_tables)

    user_msg = ConversationMessage(
        workspace_id=tenant.workspace.id,
        conversation_id=conv.id,
        role="user",
        content=safety.sanitized_text,
    )
    db.add(user_msg)

    active_cfg = db.scalar(
        select(AIProviderConfig).where(
            AIProviderConfig.workspace_id == tenant.workspace.id,
            AIProviderConfig.is_active == True,  # noqa: E712
        )
    )
    gateway = MultiProviderAIGateway(
        provider=active_cfg.provider if active_cfg else tenant.workspace.default_ai_provider,
        api_key=decrypt_secret(active_cfg.encrypted_api_key or "") if active_cfg else None,
        model_name=active_cfg.model_name if active_cfg else None,
        base_url=active_cfg.base_url if active_cfg else None,
    )

    if interp.ambiguous:
        confidence = compute_query_confidence(interp, linked, sql_valid=False)
        assistant_msg = ConversationMessage(
            workspace_id=tenant.workspace.id,
            conversation_id=conv.id,
            role="assistant",
            content=interp.clarification_question,
            intent=interp.intent,
            confidence=confidence["score"],
            clarification_needed=True,
            tokens_used=25,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return {
            "conversation_id": conv.id,
            "message": assistant_msg,
            "confidence": confidence,
            "matched_tables": linked.matched_tables,
            "suggestions": generate_suggested_questions(schema_tables),
        }

    sql, explanation = _synthesize_sql_preview(resolved_q, linked.tables, interp)
    llm_res = gateway.generate(
        "Explain SQL analytics concisely.",
        f"Question: {safety.sanitized_text}\nSQL: {sql}",
    )
    confidence = compute_query_confidence(interp, linked, sql_valid=True)

    assistant_msg = ConversationMessage(
        workspace_id=tenant.workspace.id,
        conversation_id=conv.id,
        role="assistant",
        content=explanation,
        intent=interp.intent,
        generated_sql=sql,
        explanation=explanation,
        confidence=confidence["score"],
        clarification_needed=False,
        tokens_used=llm_res.tokens_used,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "conversation_id": conv.id,
        "message": assistant_msg,
        "confidence": confidence,
        "matched_tables": linked.matched_tables,
        "matched_columns": linked.matched_columns,
        "provider": llm_res.provider,
        "suggestions": generate_suggested_questions(schema_tables),
    }


@router.post("/ask")
def ask_assistant(
    payload: AskAssistantRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Interpret natural language question, link schema, and return generated SQL & explanation."""
    return _process_assistant_turn(db, tenant, payload)


@router.post("/ask/stream")
def ask_assistant_stream(
    payload: AskAssistantRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Stream AI assistant response over Server-Sent Events (SSE)."""
    result = _process_assistant_turn(db, tenant, payload)
    msg: ConversationMessage = result["message"]

    def _event_stream():
        tokens = re.findall(r"\S+\s*", msg.content)
        for tok in tokens:
            yield f"data: {json.dumps({'type': 'token', 'content': tok})}\n\n"
        yield f"data: {json.dumps({'type': 'complete', 'conversation_id': result['conversation_id'], 'sql': msg.generated_sql, 'confidence': result['confidence']})}\n\n"

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List conversation history in the active workspace."""
    return list(
        db.scalars(
            select(Conversation)
            .where(Conversation.workspace_id == tenant.workspace.id, Conversation.user_id == tenant.user.id)
            .order_by(Conversation.updated_at.desc())
        ).all()
    )


@router.post("/conversations/{conversation_id}/save", response_model=ConversationResponse)
def toggle_save_conversation(
    conversation_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Bookmark or unbookmark a conversation."""
    conv = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.workspace_id == tenant.workspace.id,
        )
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.is_saved = not conv.is_saved
    db.commit()
    db.refresh(conv)
    return conv
